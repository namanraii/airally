"""Fetch, cache, and build a plan. Coordinates are rounded before any upstream call."""

import hashlib
import json
from collections.abc import AsyncIterator, Callable
from datetime import UTC, datetime, timedelta
from typing import Literal, TypeVar

from pydantic import BaseModel

from airally.ai.advisor import Advisor
from airally.ai.base import ChatMessage, LLMClient
from airally.ai.breaker import Breaker
from airally.ai.schemas import ChatEvent, ToolSpec
from airally.ai.slots import flatten_facts
from airally.config import Settings
from airally.core.cache import SingleFlightTTLCache, StaleBackup
from airally.core.errors import AppError
from airally.core.http import ResilientClient, UpstreamError
from airally.core.privacy import clean_text, round_coord
from airally.knowledge.loader import load_knowledge
from airally.providers.base import AirProvider, Geocoder, Place, Series, WeatherProvider
from airally.providers.fakes import FakeAir, FakeGeocoder, FakeWeather
from airally.providers.open_meteo import OpenMeteoAir, OpenMeteoGeocoder, OpenMeteoWeather
from airally.services.contracts import AirResponse, LocationIn, PlanMeta, PlanRequest, PlanResponse, Profile
from airally.services.engine import air_snapshot, choose_scale, compose_facts, merge_hours

T = TypeVar("T", bound=BaseModel)


class Services:
    """Why: one object owns caches and providers so routes stay thin."""

    def __init__(self, settings: Settings, *, clock: Callable[[], datetime] | None = None) -> None:
        self.settings = settings
        self.clock = clock or (lambda: datetime.now(UTC))
        self.http = ResilientClient(timeout_s=settings.http_timeout_s, retries=settings.http_retries)
        self.air: AirProvider
        self.weather: WeatherProvider
        self.geo: Geocoder
        self.air, self.weather, self.geo = _providers(settings, self.http)
        self.air_cache: SingleFlightTTLCache[tuple[float, float], Series] = SingleFlightTTLCache(settings.air_cache_ttl_s)
        self.weather_cache: SingleFlightTTLCache[tuple[float, float], Series] = SingleFlightTTLCache(
            settings.weather_cache_ttl_s
        )
        self.geo_cache: SingleFlightTTLCache[str, list[Place]] = SingleFlightTTLCache(settings.geocode_cache_ttl_s)
        self.plan_cache: SingleFlightTTLCache[str, PlanResponse] = SingleFlightTTLCache(settings.plan_cache_ttl_s)
        self.stale: StaleBackup[tuple[float, float], Series] = StaleBackup(settings.stale_cache_ttl_s)
        self.advisor = Advisor(
            _language_model(settings),
            Breaker(settings.llm_breaker_threshold, settings.llm_breaker_cooldown_s),
            timeout_s=settings.llm_timeout_s,
            max_tokens=settings.llm_max_output_tokens,
        )

    async def search(self, query: str) -> list[Place]:
        """Why: geocoding is cached for a day because city coordinates do not move."""
        return await self.geo_cache.get_or_load(query.lower(), lambda: self.geo.search(query))

    async def air_view(self, lat: float, lon: float, scale: str) -> AirResponse:
        """Why: the first screen is air data only, so it does not wait on the model."""
        series, freshness, age = await self._air(lat, lon)
        weather = await self._weather(lat, lon)
        hours = merge_hours(series.hours, weather.hours)
        if not hours:
            raise AppError("AIR_DATA_UNAVAILABLE", "Live air data is temporarily unavailable.", 503)
        now = _local(self.clock(), series.utc_offset_seconds)
        aqi, smog, windows, future = air_snapshot(hours, now=now, scale=scale)
        pm = future[0].pm2_5 or 0
        text = load_knowledge().thresholds
        return AirResponse(
            aqi=aqi,
            smog=smog,
            windows=windows,
            series_pm25=[round(point.pm2_5 or pm, 1) for point in future],
            series_time=[point.time[11:16] for point in future],
            freshness=freshness,
            age_minutes=age,
            confidence_label=str(text["confidence_label"]["en"]),
            scale=scale,
            disclaimer=str(text["disclaimer"]["en"]),
        )

    async def plan(self, request: PlanRequest) -> PlanResponse:
        """Why: identical plans in the same hour share one upstream read and one model call."""
        lat = round_coord(request.location.lat)
        lon = round_coord(request.location.lon)
        scale = choose_scale(request.location.country, request.scale)
        key = _plan_key(lat, lon, self.clock(), request.profile, request.language, scale)
        hit = self.plan_cache.contains(key)

        async def load() -> PlanResponse:
            """Why: the cache stores the built plan, and a hit rewrites only the cache flag."""
            return await self._build(request, lat, lon, scale, key)

        response = await self.plan_cache.get_or_load(key, load)
        if hit:
            return response.model_copy(update={"meta": response.meta.model_copy(update={"cache": "hit"})})
        return response

    async def _build(self, request: PlanRequest, lat: float, lon: float, scale: str, key: str) -> PlanResponse:
        series, freshness, age = await self._air(lat, lon)
        weather = await self._weather(lat, lon)
        hours = merge_hours(series.hours, weather.hours)
        now = _local(self.clock(), series.utc_offset_seconds)
        try:
            facts = compose_facts(
                hours,
                now=now,
                profile=request.profile,
                language=request.language,
                scale=scale,
                label=clean_text(request.location.label, 120),
                country=request.location.country.upper(),
            )
        except ValueError as exc:
            raise AppError("AIR_DATA_UNAVAILABLE", "Live air data is temporarily unavailable.", 503) from exc
        narrative, source = await self.advisor.narrate(facts, flatten_facts(facts))
        text = load_knowledge().thresholds
        lang = "hi" if request.language == "hi" else "en"
        return PlanResponse(
            facts=facts,
            narrative=narrative,
            meta=PlanMeta(
                narrative_source=source,
                data_freshness=freshness,
                data_age_minutes=age,
                cache="miss",
                disclaimer=str(text["disclaimer"][lang]),
                confidence_label=str(text["confidence_label"][lang]),
                facts_ref=key,
            ),
        )

    async def _air(self, lat: float, lon: float) -> tuple[Series, Literal["fresh", "stale"], int]:
        key = (round_coord(lat), round_coord(lon))
        try:
            series = await self.air_cache.get_or_load(key, lambda: self.air.hourly(key[0], key[1]))
            self.stale.remember(key, self.clock().timestamp(), series)
            return series, "fresh", 0
        except UpstreamError as exc:
            saved = self.stale.recall(key)
            if saved is None:
                raise AppError("AIR_DATA_UNAVAILABLE", "Live air data is temporarily unavailable.", 503) from exc
            stored_at, series = saved
            age = max(0, int((self.clock().timestamp() - stored_at) / 60))
            return series, "stale", age

    async def _weather(self, lat: float, lon: float) -> Series:
        key = (round_coord(lat), round_coord(lon))
        try:
            return await self.weather_cache.get_or_load(key, lambda: self.weather.hourly(key[0], key[1]))
        except UpstreamError:
            return Series(hours=[])

    async def aclose(self) -> None:
        """Why: the shared HTTP client should close when the process stops."""
        await self.http.aclose()


def build_services(settings: Settings) -> Services:
    """Why: production and tests construct the same object, with fakes selected by config."""
    return Services(settings)


def _providers(settings: Settings, client: ResilientClient) -> tuple[AirProvider, WeatherProvider, Geocoder]:
    if settings.app_env == "test" or settings.use_fakes:
        return FakeAir(), FakeWeather(), FakeGeocoder()
    return OpenMeteoAir(client), OpenMeteoWeather(client), OpenMeteoGeocoder(client)


def _language_model(settings: Settings) -> LLMClient:
    if settings.app_env == "test" or settings.use_fakes or settings.gemini_api_key is None or not settings.gemini_model:
        return _DownModel()
    from airally.ai.gemini import GeminiClient

    return GeminiClient(settings.gemini_api_key.get_secret_value(), settings.gemini_model)


class _DownModel:
    """Why: a missing key must fall back to rules instead of pretending a model wrote the text."""

    calls = 0

    async def generate_structured(
        self,
        *,
        system: str,
        user: str,
        schema: type[T],
        max_output_tokens: int,
        timeout_s: float,
    ) -> T:
        """Why: raising a timeout sends the advisor down the rule path instead of inventing text."""
        self.calls += 1
        raise TimeoutError("llm_unconfigured")

    def chat_stream(
        self,
        *,
        system: str,
        messages: list[ChatMessage],
        tools: list[ToolSpec],
        max_output_tokens: int,
        timeout_s: float,
    ) -> AsyncIterator[ChatEvent]:
        """Why: chat uses the same unconfigured signal so it cannot claim a model wrote the reply."""
        raise TimeoutError("llm_unconfigured")


def _plan_key(lat: float, lon: float, now: datetime, profile: Profile, language: str, scale: str) -> str:
    payload = {
        "lat": lat,
        "lon": lon,
        "hour": now.strftime("%Y-%m-%dT%H"),
        "profile": profile.model_dump(mode="json"),
        "language": language,
        "scale": scale,
    }
    return hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()


def _local(now: datetime, offset: int) -> datetime:
    base = now if now.tzinfo else now.replace(tzinfo=UTC)
    return (base + timedelta(seconds=offset)).replace(tzinfo=None)


def rounded_location(location: LocationIn) -> tuple[float, float]:
    """Why: tests and routes share the same rounding rule."""
    return round_coord(location.lat), round_coord(location.lon)
