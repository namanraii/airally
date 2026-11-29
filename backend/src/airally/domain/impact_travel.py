"""Commute mode-change emissions. Factors are cited UK proxies, labelled as such."""

from typing import Any

from airally.domain.impact_shared import ImpactContext, finish, note
from airally.domain.models import ImpactEstimate
from airally.knowledge.loader import factor, load_knowledge

_KEYS = {
    "car": "car_petrol_kgco2e_per_km",
    "two_wheeler": "two_wheeler_kgco2e_per_km",
    "bus_metro": "bus_kgco2e_per_pkm",
    "cycle": "cycle_walk_kgco2e_per_km",
    "walk": "cycle_walk_kgco2e_per_km",
    "wfh": "cycle_walk_kgco2e_per_km",
}


def commute_change(ctx: ImpactContext, to_mode: str) -> ImpactEstimate:
    """Why: a mode change shows kilograms from cited factors, with a proxy range."""
    saved, low, high = _saved(ctx, to_mode)
    text = note(
        ctx.language,
        "Factors are DESNZ 2025 UK values used as a labelled proxy outside the UK.",
        "अंक DESNZ 2025 के ब्रिटेन कारक हैं, भारत के लिए स्पष्ट प्रॉक्सी।",
    )
    return finish(
        language=ctx.language,
        metric="co2e_avoided",
        value=saved,
        low=low,
        high=high,
        unit="kgCO2e/month",
        scope="emissions",
        confidence="low",
        normalized=min(1.0, max(saved, 0.0) / 30),
        notes=[text],
    )


def _saved(ctx: ImpactContext, to_mode: str) -> tuple[float, float, float]:
    emissions = load_knowledge().emissions
    weeks = factor(_as_dict(emissions["weeks_per_month"])).value
    distance = ctx.commute_km * 2 * ctx.commute_days * weeks
    current = mode_factor(ctx.commute_mode, emissions)
    target, low_factor, high_factor = _target(to_mode, emissions)
    point = (current - target) * distance
    bounds = [(current - high_factor) * distance, (current - low_factor) * distance, point]
    return point, min(bounds), max(bounds)


def mode_factor(mode: str, emissions: dict[str, Any]) -> float:
    """Why: carpool is half a car, and every other mode points at one cited factor."""
    if mode == "carpool":
        return factor(_as_dict(emissions["car_petrol_kgco2e_per_km"])).value / 2
    key = _KEYS.get(mode, "car_petrol_kgco2e_per_km")
    return factor(_as_dict(emissions[key])).value


def _target(mode: str, emissions: dict[str, Any]) -> tuple[float, float, float]:
    if mode == "bus_metro":
        bus = factor(_as_dict(emissions["bus_kgco2e_per_pkm"])).value
        metro = factor(_as_dict(emissions["metro_kgco2e_per_pkm"])).value
        return (bus + metro) / 2, metro, bus
    value = mode_factor(mode, emissions)
    return value, value, value


def _as_dict(value: object) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise ValueError("Emission factor block is not an object")
    return value
