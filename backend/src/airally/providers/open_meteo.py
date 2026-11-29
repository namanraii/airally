"""Open-Meteo air, weather, and geocoding. No API key. Data is CAMS model output."""

from typing import Any

from pydantic import BaseModel, ConfigDict, ValidationError

from airally.core.http import ResilientClient, UpstreamError
from airally.core.privacy import clean_text, round_coord
from airally.providers.base import Place, Series
from airally.providers.parse import air_hours, offset_seconds, weather_hours

_AIR = "https://air-quality-api.open-meteo.com/v1/air-quality"
_WEATHER = "https://api.open-meteo.com/v1/forecast"
_GEO = "https://geocoding-api.open-meteo.com/v1/search"


class _GeoItem(BaseModel):
    """Why: a geocoder row is validated before its label is shown to anyone."""

    model_config = ConfigDict(extra="ignore")
    name: str
    latitude: float
    longitude: float
    country_code: str
    timezone: str = "UTC"
    admin1: str = ""


class OpenMeteoAir:
    """Why: the live air path is one class so the cache and the fake can replace it."""

    def __init__(self, client: ResilientClient) -> None:
        self._client = client

    async def hourly(self, lat: float, lon: float) -> Series:
        """Why: past plus forecast hours let the index use a 24-hour mean."""
        params = _params(lat, lon, "pm2_5,pm10,nitrogen_dioxide,ozone")
        params["past_days"] = "1"
        params["forecast_days"] = "3"
        payload = await self._client.get_json(_AIR, params)
        return Series(hours=air_hours(payload), utc_offset_seconds=offset_seconds(payload))


class OpenMeteoWeather:
    """Why: stagnation needs weather, but the plan still runs if this call fails."""

    def __init__(self, client: ResilientClient) -> None:
        self._client = client

    async def hourly(self, lat: float, lon: float) -> Series:
        """Why: boundary-layer height is requested and treated as optional by the parser."""
        fields = "temperature_2m,relative_humidity_2m,wind_speed_10m,boundary_layer_height"
        params = _params(lat, lon, fields)
        params["past_days"] = "1"
        params["forecast_days"] = "3"
        payload = await self._client.get_json(_WEATHER, params)
        return Series(hours=weather_hours(payload), utc_offset_seconds=offset_seconds(payload))


class OpenMeteoGeocoder:
    """Why: city search is cached and cleaned, and it never accepts a free-form profile."""

    def __init__(self, client: ResilientClient) -> None:
        self._client = client

    async def search(self, query: str) -> list[Place]:
        """Why: typeahead needs a short, safe list, not the raw geocoder document."""
        payload = await self._client.get_json(_GEO, {"name": query, "count": "5", "language": "en", "format": "json"})
        return [_place(item) for item in _results(payload)]


def _params(lat: float, lon: float, hourly: str) -> dict[str, str]:
    return {
        "latitude": f"{round_coord(lat):.2f}",
        "longitude": f"{round_coord(lon):.2f}",
        "hourly": hourly,
        "timezone": "auto",
    }


def _results(payload: dict[str, Any]) -> list[dict[str, Any]]:
    rows = payload.get("results") or []
    if not isinstance(rows, list):
        raise UpstreamError("bad_shape")
    return [row for row in rows if isinstance(row, dict)]


def _place(row: dict[str, Any]) -> Place:
    try:
        item = _GeoItem.model_validate(row)
    except ValidationError as exc:
        raise UpstreamError("bad_shape") from exc
    label = item.name if not item.admin1 else f"{item.name}, {item.admin1}"
    return Place(
        label=clean_text(label, 120),
        lat=item.latitude,
        lon=item.longitude,
        country=item.country_code.upper(),
        timezone=clean_text(item.timezone, 64),
    )
