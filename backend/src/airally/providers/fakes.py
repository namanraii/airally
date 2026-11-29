"""Deterministic providers and a scripted language-model fake. Tests never need a key."""

import math
from datetime import UTC, datetime, timedelta

# Re-exported so the spec's fake-LLM location stays importable from this module.
from airally.ai.fake_llm import FakeLLM as FakeLLM
from airally.core.http import UpstreamError
from airally.domain.models import HourPoint
from airally.providers.base import Place, Series


class FakeAir:
    """Why: demo mode and CI need a smoggy week that does not depend on the network."""

    def __init__(self, *, fail: bool = False, now: datetime | None = None) -> None:
        self.fail = fail
        self.calls = 0
        self.now = now or datetime(2026, 1, 15, 8, 0, tzinfo=UTC)

    async def hourly(self, lat: float, lon: float) -> Series:
        """Why: the same coordinates always return the same hours, so snapshots are stable."""
        self.calls += 1
        if self.fail or (abs(lat) < 0.001 and abs(lon) < 0.001):
            raise UpstreamError("air_unavailable")
        start = self.now - timedelta(hours=24)
        hours = [_air_hour(start + timedelta(hours=step)) for step in range(24 + 48)]
        return Series(hours=hours, utc_offset_seconds=0)


class FakeWeather:
    """Why: stagnation tests need wind and humidity even when the air fake is enough for AQI."""

    def __init__(self, *, fail: bool = False, now: datetime | None = None) -> None:
        self.fail = fail
        self.calls = 0
        self.now = now or datetime(2026, 1, 15, 8, 0, tzinfo=UTC)

    async def hourly(self, lat: float, lon: float) -> Series:
        """Why: a failed weather call is a first-class case, not an unexpected exception."""
        self.calls += 1
        if self.fail:
            raise UpstreamError("weather_unavailable")
        start = self.now - timedelta(hours=24)
        hours = [_weather_hour(start + timedelta(hours=step)) for step in range(24 + 48)]
        return Series(hours=hours, utc_offset_seconds=0)


class FakeGeocoder:
    """Why: typeahead tests need a few cities, including one that forces an air outage."""

    async def search(self, query: str) -> list[Place]:
        """Why: matching is local and case-insensitive so the UI test does not hit DNS."""
        needle = query.lower()
        return [place for place in _PLACES if needle in place.label.lower()]


def _air_hour(moment: datetime) -> HourPoint:
    hour = moment.hour
    pm = 35 + 160 * math.exp(-((hour - 8) ** 2) / 10) + 120 * math.exp(-((hour - 19) ** 2) / 12)
    return HourPoint(
        time=moment.strftime("%Y-%m-%dT%H:%M"),
        hour=hour,
        pm2_5=round(pm, 1),
        pm10=round(pm * 1.8, 1),
        no2=round(20 + pm / 8, 1),
        o3=round(40 + (12 - abs(hour - 14)) * 2, 1),
    )


def _weather_hour(moment: datetime) -> HourPoint:
    hour = moment.hour
    return HourPoint(
        time=moment.strftime("%Y-%m-%dT%H:%M"),
        hour=hour,
        wind_kmh=1 if hour < 11 else 16,
        temp_c=5 if hour < 10 else 18,
        humidity=95 if hour < 11 else 40,
        boundary_layer_m=80 if hour < 10 else 1100,
    )


_PLACES = [
    Place(label="Delhi, Delhi", lat=28.61, lon=77.21, country="IN", timezone="Asia/Kolkata"),
    Place(label="Mumbai, Maharashtra", lat=19.07, lon=72.88, country="IN", timezone="Asia/Kolkata"),
    Place(label="London, England", lat=51.51, lon=-0.13, country="GB", timezone="Europe/London"),
    Place(label="Outage City", lat=0.0, lon=0.0, country="ZZ", timezone="UTC"),
]
