"""Deterministic plan assembly. No network and no model calls."""

from datetime import datetime

from airally.domain.aqi import compute_aqi
from airally.domain.models import (
    ActionView,
    AqiResult,
    Category,
    HourPoint,
    PlanFacts,
    StagnationResult,
    TimeBlock,
    WindowChoice,
)
from airally.domain.routine import build_routine
from airally.domain.stagnation import smog_trap, smog_trap_hour
from airally.domain.windows import best_and_worst
from airally.knowledge.loader import load_knowledge
from airally.services.actions import chosen_actions, ids_by_kind, members
from airally.services.contracts import Profile

_KIND = {
    "shift_exercise": "exercise",
    "shift_ventilation": "ventilation",
    "shift_commute": "commute",
}


def merge_hours(air: list[HourPoint], weather: list[HourPoint]) -> list[HourPoint]:
    """Why: pollutants and weather are fetched separately and must share one timeline."""
    by_time = {point.time: point for point in weather}
    merged: list[HourPoint] = []
    for point in air:
        other = by_time.get(point.time)
        merged.append(point if other is None else _overlay(point, other))
    return merged


def nearest_index(hours: list[HourPoint], now: datetime) -> int:
    """Why: the current hour is the anchor for both the 24-hour mean and the forecast."""
    target = now.replace(tzinfo=None)
    return min(range(len(hours)), key=lambda index: abs(_stamp(hours[index]) - target).total_seconds())


def compose_facts(
    hours: list[HourPoint],
    *,
    now: datetime,
    profile: Profile,
    language: str,
    scale: str,
    label: str,
    country: str,
) -> PlanFacts:
    """Why: one function turns hours and a profile into the fact sheet the model may see."""
    past, future = _horizon(hours, now)
    aqi = compute_aqi(**_averages(past, scale), scale=scale)
    category, value = aqi.category, aqi.value
    if not aqi.valid or category is None or value is None:
        raise ValueError("aqi_unavailable")
    return _plan_facts(future, category, value, aqi.dominant_pollutant, profile, language, scale, label, country)


def air_snapshot(
    hours: list[HourPoint], *, now: datetime, scale: str
) -> tuple[AqiResult, StagnationResult, dict[str, WindowChoice], list[HourPoint]]:
    """Why: the fast air route reuses the same hours, index, and windows as the plan."""
    past, future = _horizon(hours, now)
    aqi = compute_aqi(**_averages(past, scale), scale=scale)
    return aqi, _smog(future), _windows(future), future


def _horizon(hours: list[HourPoint], now: datetime) -> tuple[list[HourPoint], list[HourPoint]]:
    index = nearest_index(hours, now)
    past = hours[max(0, index - 23) : index + 1]
    future = hours[index : index + 48] or hours[-1:]
    return past, future


def _plan_facts(
    future: list[HourPoint],
    category: Category,
    value: int,
    pollutant: str | None,
    profile: Profile,
    language: str,
    scale: str,
    label: str,
    country: str,
) -> PlanFacts:
    pm_now = _current_pm(future)
    smog = _smog(future)
    windows = _windows(future)
    usual_pm = _pm_at(future, profile.usual_exercise_hour, pm_now)
    actions = chosen_actions(profile, category.severity, pm_now, smog.level, windows, language, usual_pm)
    return PlanFacts(
        location_label=label,
        country=country,
        scale=scale,
        aqi_value=value,
        aqi_category=category.label_hi if language == "hi" else category.label,
        aqi_severity=category.severity,
        dominant_pollutant=_pollutant_name(pollutant),
        smog_trap_index=None if smog.index is None else round(smog.index, 1),
        smog_trap_level=smog.level,
        pm25_trend=smog.trend,
        pm25_now=round(pm_now, 1),
        windows=windows,
        actions=actions,
        routine_today=_routine(windows, actions),
        routine_tomorrow_summary_key="tomorrow_ready",
        household=members(profile),
        confidence_label=_text("confidence_label", language),
        series_pm25=[round(point.pm2_5 or pm_now, 1) for point in future],
        series_time=[point.time[11:16] for point in future],
        language="hi" if language == "hi" else "en",
    )


def _routine(windows: dict[str, WindowChoice], actions: list[ActionView]) -> list[TimeBlock]:
    return build_routine(
        exercise=windows.get("exercise"),
        ventilation=windows.get("ventilation"),
        commute=windows.get("commute"),
        avoid=windows.get("avoid"),
        action_ids=ids_by_kind(actions, load_knowledge().actions),
    )


def choose_scale(country: str, requested: str | None) -> str:
    """Why: India defaults to NAQI and everywhere else defaults to the US index, unless chosen."""
    if requested in {"naqi_in", "us_epa"}:
        return requested
    if country.upper() == "IN":
        return "naqi_in"
    return "us_epa"


def _overlay(air: HourPoint, weather: HourPoint) -> HourPoint:
    return air.model_copy(
        update={
            "wind_kmh": weather.wind_kmh,
            "temp_c": weather.temp_c,
            "humidity": weather.humidity,
            "boundary_layer_m": weather.boundary_layer_m,
        }
    )


def _stamp(point: HourPoint) -> datetime:
    return datetime.fromisoformat(point.time)


def _averages(hours: list[HourPoint], scale: str) -> dict[str, float | None]:
    block = load_knowledge().thresholds["aqi"][scale]["averaging"]
    return {
        "pm2_5": _mean([point.pm2_5 for point in hours], int(block["pm2_5"])),
        "pm10": _mean([point.pm10 for point in hours], int(block["pm10"])),
        "no2": _mean([point.no2 for point in hours], int(block["no2"])),
        "o3": _mean([point.o3 for point in hours], int(block["o3"])),
    }


def _pollutant_name(key: str | None) -> str | None:
    if key is None:
        return None
    labels = load_knowledge().thresholds["pollutant_labels"]
    return str(labels.get(key, key))


def _text(name: str, language: str) -> str:
    block = load_knowledge().thresholds[name]
    return str(block["hi"] if language == "hi" else block["en"])


def _mean(values: list[float | None], count: int) -> float | None:
    chosen = [value for value in values[-count:] if value is not None]
    if not chosen:
        return None
    return sum(chosen) / len(chosen)


def _pm_at(hours: list[HourPoint], hour: int | None, fallback: float) -> float:
    if hour is None:
        return fallback
    for point in hours:
        if point.hour == hour and point.pm2_5 is not None:
            return point.pm2_5
    return fallback


def _current_pm(hours: list[HourPoint]) -> float:
    for point in hours:
        if point.pm2_5 is not None:
            return point.pm2_5
    return 0.0


def _smog(hours: list[HourPoint]) -> StagnationResult:
    scores = [
        smog_trap_hour(
            wind_kmh=point.wind_kmh,
            temp_c=point.temp_c,
            humidity=point.humidity,
            boundary_layer_m=point.boundary_layer_m,
        )
        for point in hours
    ]
    upcoming = [point.pm2_5 for point in hours[:12] if point.pm2_5 is not None]
    return smog_trap(scores[:12], upcoming)


def _windows(hours: list[HourPoint]) -> dict[str, WindowChoice]:
    config = load_knowledge().thresholds
    values = [point.pm2_5 or 0.0 for point in hours]
    clock = [point.hour for point in hours]
    labels = [point.time[11:16] for point in hours]
    activity = set(range(int(config["activity_hours"]["start"]), int(config["activity_hours"]["end"])))
    commute: set[int] = set()
    for start, end in config["commute_hours"]:
        commute.update(range(int(start), int(end)))
    lengths = config["window_lengths"]
    exercise, avoid = best_and_worst(values, clock, labels, length=int(lengths["exercise"]), allowed=activity)
    ventilation, _ = best_and_worst(values, clock, labels, length=int(lengths["ventilation"]), allowed=activity)
    commute_window, _ = best_and_worst(values, clock, labels, length=int(lengths["commute"]), allowed=commute)
    windows: dict[str, WindowChoice] = {}
    if exercise is not None:
        windows["exercise"] = exercise
    if ventilation is not None:
        windows["ventilation"] = ventilation
    if commute_window is not None:
        windows["commute"] = commute_window
    if avoid is not None:
        windows["avoid"] = avoid
    return windows
