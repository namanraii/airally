"""Winter smog-trap heuristic. It is not a calibrated forecast and the UI says so."""

from typing import Any, Literal

from airally.domain.models import StagnationResult
from airally.knowledge.loader import load_knowledge


def active_weights(weights: dict[str, float]) -> dict[str, float]:
    """Why: a missing mixing-height term must not silently change the other weights' meaning."""
    total = sum(weights.values())
    if total <= 0:
        raise ValueError("Stagnation weights must be positive")
    return {key: value / total for key, value in weights.items()}


def smog_trap_hour(
    *,
    wind_kmh: float | None,
    temp_c: float | None,
    humidity: float | None,
    boundary_layer_m: float | None,
) -> float | None:
    """Why: each hour needs its own score so the daily label is an average, not a guess."""
    if wind_kmh is None or temp_c is None or humidity is None:
        return None
    config = load_knowledge().thresholds["stagnation"]
    terms = {
        "low_wind": _below(wind_kmh, float(config["low_wind_kmh"]), float(config["low_wind_kmh"])),
        "cold": _below(temp_c, float(config["cold_c"]), float(config["cold_span_c"])),
        "humidity": _above(humidity, float(config["humidity_start"]), float(config["humidity_span"])),
    }
    weights = {key: float(value) for key, value in config["weights"].items()}
    if boundary_layer_m is None:
        weights.pop("shallow_mixing", None)
    else:
        terms["shallow_mixing"] = _below(
            boundary_layer_m, float(config["mixing_height_m"]), float(config["mixing_height_m"])
        )
    scaled = active_weights(weights)
    return 100 * sum(scaled[key] * terms[key] for key in scaled)


def smog_trap(hourly: list[float | None], pm25_next: list[float]) -> StagnationResult:
    """Why: the screen needs one daily label plus the trend, both derived from the hours."""
    config = load_knowledge().thresholds["stagnation"]
    scores = [score for score in hourly if score is not None]
    if not scores:
        return StagnationResult(index=None, level="unknown", trend=pm25_trend(pm25_next), hourly_index=[])
    index = max(scores)
    return StagnationResult(
        index=index,
        level=_level(index, config),
        trend=pm25_trend(pm25_next),
        hourly_index=[score for score in hourly if score is not None],
    )


def pm25_trend(values: list[float]) -> Literal["rising", "flat", "falling", "unknown"]:
    """Why: a rising or falling next half-day changes the plan even when the current hour is calm."""
    if len(values) < 4:
        return "unknown"
    delta = float(load_knowledge().thresholds["stagnation"]["trend_half_delta_ug"])
    mid = len(values) // 2
    change = _mean(values[mid:]) - _mean(values[:mid])
    if change > delta:
        return "rising"
    if change < -delta:
        return "falling"
    return "flat"


def _below(value: float, start: float, span: float) -> float:
    if span <= 0 or value >= start:
        return 0.0
    return min(1.0, (start - value) / span)


def _above(value: float, start: float, span: float) -> float:
    if span <= 0 or value <= start:
        return 0.0
    return min(1.0, (value - start) / span)


def _level(index: float, config: dict[str, Any]) -> Literal["low", "elevated", "high"]:
    if index >= float(config["level_high"]):
        return "high"
    if index >= float(config["level_elevated"]):
        return "elevated"
    return "low"


def _mean(values: list[float]) -> float:
    return sum(values) / len(values)
