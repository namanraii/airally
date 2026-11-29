"""Contract tests against the Open-Meteo shape, with the network mocked."""

import httpx
import pytest
import respx

from airally.core.http import ResilientClient, UpstreamError
from airally.providers.open_meteo import OpenMeteoAir, OpenMeteoGeocoder, OpenMeteoWeather

_AIR = "https://air-quality-api.open-meteo.com/v1/air-quality"
_WEATHER = "https://api.open-meteo.com/v1/forecast"
_GEO = "https://geocoding-api.open-meteo.com/v1/search"


def _hours(names: list[str]) -> dict[str, object]:
    times = [f"2026-01-15T{hour:02d}:00" for hour in range(24)]
    hourly: dict[str, object] = {"time": times}
    for name in names:
        hourly[name] = [float(hour + 1) for hour in range(24)]
    return {"utc_offset_seconds": 19800, "hourly": hourly}


@pytest.mark.asyncio
async def test_coordinates_rounded_before_upstream_call() -> None:
    with respx.mock:
        route = respx.get(_AIR).mock(return_value=httpx.Response(200, json=_hours(["pm2_5", "pm10", "nitrogen_dioxide", "ozone"])))
        client = ResilientClient(retries=0)
        await OpenMeteoAir(client).hourly(28.6139, 77.2094)
        assert route.calls.last.request.url.params["latitude"] == "28.61"
        assert route.calls.last.request.url.params["longitude"] == "77.21"
        await client.aclose()


@pytest.mark.asyncio
async def test_weather_parses_without_boundary_layer() -> None:
    payload = _hours(["temperature_2m", "relative_humidity_2m", "wind_speed_10m"])
    with respx.mock:
        respx.get(_WEATHER).mock(return_value=httpx.Response(200, json=payload))
        client = ResilientClient(retries=0)
        series = await OpenMeteoWeather(client).hourly(28.61, 77.21)
        assert series.hours[0].boundary_layer_m is None
        assert series.utc_offset_seconds == 19800
        await client.aclose()


@pytest.mark.asyncio
async def test_geocoder_strips_and_rejects_bad_shape() -> None:
    with respx.mock:
        respx.get(_GEO).mock(
            return_value=httpx.Response(
                200,
                json={
                    "results": [
                        {
                            "name": "Delhi\n",
                            "latitude": 28.6,
                            "longitude": 77.2,
                            "country_code": "in",
                            "timezone": "Asia/Kolkata",
                            "admin1": "Delhi",
                        }
                    ]
                },
            )
        )
        client = ResilientClient(retries=0)
        places = await OpenMeteoGeocoder(client).search("delhi")
        assert places[0].country == "IN"
        assert "\n" not in places[0].label
        await client.aclose()


@pytest.mark.asyncio
async def test_malformed_air_is_rejected() -> None:
    with respx.mock:
        respx.get(_AIR).mock(return_value=httpx.Response(200, json={"hourly": {}}))
        client = ResilientClient(retries=0)
        with pytest.raises(UpstreamError):
            await OpenMeteoAir(client).hourly(1, 1)
        await client.aclose()
