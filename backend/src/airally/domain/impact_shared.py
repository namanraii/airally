"""Shared impact result builder. Honesty text is attached here so no estimator can skip it."""

from dataclasses import dataclass
from typing import Literal

from airally.domain.models import Confidence, ImpactEstimate, Scope


@dataclass(frozen=True)
class ImpactContext:
    """Why: estimators stay pure by reading one frozen snapshot of the plan."""

    pm_now: float
    exercise_usual: float
    exercise_best: float
    commute_usual: float
    commute_best: float
    group: str
    room_area: float
    leakiness: str
    cadr: float | None
    commute_mode: str
    commute_km: float
    commute_days: int
    community_households: int
    language: str

_HONEST: dict[str, dict[str, str]] = {
    "en": {
        "household_exposure": "This is the change in this household's own exposure, not a change in city AQI.",
        "emissions": "This is this household's emissions scenario, not a measurable change in city AQI.",
        "city_scenario": "City AQI changes only if many households act. This multiplies one home by the scenario size.",
    },
    "hi": {
        "household_exposure": "यह इस घर के अपने संपर्क में बदलाव है, शहर के AQI में नहीं।",
        "emissions": "यह इस घर के उत्सर्जन का परिदृश्य है, शहर के AQI का माप नहीं।",
        "city_scenario": "शहर का AQI तभी बदलता है जब बहुत से घर साथ करें। यह एक घर को परिदृश्य से गुणा करता है।",
    },
}


def note(language: str, en: str, hi: str) -> str:
    """Why: assumption text has to follow the language the household asked for."""
    return hi if language == "hi" else en


def finish(
    *,
    language: str,
    metric: str,
    value: float | None,
    low: float | None,
    high: float | None,
    unit: str,
    scope: Scope,
    confidence: Confidence,
    normalized: float,
    notes: list[str],
) -> ImpactEstimate:
    """Why: one builder keeps the range ordered and adds the household-versus-city line."""
    ordered_low, ordered_high = _span(value, low, high)
    return ImpactEstimate(
        metric=metric,
        value=value,
        low=ordered_low,
        high=ordered_high,
        unit=unit,
        assumptions=[*notes, _HONEST.get(language, _HONEST["en"])[scope]],
        confidence=confidence,
        scope=scope,
        normalized=min(1.0, max(normalized, 0.0)),
    )


def percent_norm(value: float) -> float:
    """Why: ranking needs a 0 to 1 impact so a percent and a kilogram can share one formula."""
    return min(1.0, max(value, 0.0) / 100)


def _span(
    value: float | None,
    low: float | None,
    high: float | None,
) -> tuple[float | None, float | None]:
    if value is None:
        return low, high
    bounds = [value, *(item for item in (low, high) if item is not None)]
    return min(bounds), max(bounds)


ScopeName = Literal["household_exposure", "emissions", "city_scenario"]
