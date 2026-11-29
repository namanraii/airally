"""Provider protocols. Services depend on these, not on a particular vendor."""

from typing import Protocol

from pydantic import BaseModel

from airally.domain.models import HourPoint


class Series(BaseModel):
    """Why: air and weather both come back as hours plus the offset used to find 'now'."""

    hours: list[HourPoint]
    utc_offset_seconds: int = 0


class Place(BaseModel):
    """Why: search results are already cleaned before they reach the browser."""

    label: str
    lat: float
    lon: float
    country: str
    timezone: str


class AirProvider(Protocol):
    """Why: the plan can swap a live feed for a fake without changing the service."""

    async def hourly(self, lat: float, lon: float) -> Series: ...


class WeatherProvider(Protocol):
    """Why: weather is optional, so it has its own port and its own failure mode."""

    async def hourly(self, lat: float, lon: float) -> Series: ...


class Geocoder(Protocol):
    """Why: city search stays behind a protocol so tests never call the network."""

    async def search(self, query: str) -> list[Place]: ...
