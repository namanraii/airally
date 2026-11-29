"""Turn Open-Meteo JSON into hour points. Unknown shapes fail closed."""

from typing import Any

from airally.core.http import UpstreamError
from airally.domain.models import HourPoint


def air_hours(payload: dict[str, Any]) -> list[HourPoint]:
    """Why: pollutant names from the vendor are mapped once, before any index maths."""
    hourly = _hourly(payload)
    return [
        HourPoint(
            time=str(stamp),
            hour=_hour(str(stamp)),
            pm2_5=_at(hourly, "pm2_5", index),
            pm10=_at(hourly, "pm10", index),
            no2=_at(hourly, "nitrogen_dioxide", index),
            o3=_at(hourly, "ozone", index),
        )
        for index, stamp in enumerate(hourly["time"])
    ]


def weather_hours(payload: dict[str, Any]) -> list[HourPoint]:
    """Why: wind, temperature, humidity, and mixing height share the air hour's clock."""
    hourly = _hourly(payload)
    return [
        HourPoint(
            time=str(stamp),
            hour=_hour(str(stamp)),
            wind_kmh=_at(hourly, "wind_speed_10m", index),
            temp_c=_at(hourly, "temperature_2m", index),
            humidity=_at(hourly, "relative_humidity_2m", index),
            boundary_layer_m=_at(hourly, "boundary_layer_height", index),
        )
        for index, stamp in enumerate(hourly["time"])
    ]


def offset_seconds(payload: dict[str, Any]) -> int:
    """Why: 'now' has to be in the same clock as the hourly timestamps."""
    raw = payload.get("utc_offset_seconds", 0)
    return int(raw) if isinstance(raw, int | float) else 0


def _hourly(payload: dict[str, Any]) -> dict[str, Any]:
    hourly = payload.get("hourly")
    if not isinstance(hourly, dict) or not isinstance(hourly.get("time"), list):
        raise UpstreamError("bad_shape")
    return hourly


def _at(hourly: dict[str, Any], key: str, index: int) -> float | None:
    column = hourly.get(key)
    if not isinstance(column, list) or index >= len(column):
        return None
    value = column[index]
    if isinstance(value, int | float):
        return float(value)
    return None


def _hour(stamp: str) -> int:
    clock = stamp.split("T")[-1]
    return int(clock.split(":")[0]) % 24
