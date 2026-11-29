"""Single-zone indoor PM2.5. Steady state, with a range from published parameter bounds."""

from airally.domain.models import IndoorResult
from airally.knowledge.loader import load_knowledge


def indoor_pm25(
    *,
    c_out: float,
    room_area_m2: float,
    leakiness: str,
    cadr_m3h: float,
) -> IndoorResult:
    """Why: the lab has to show indoor PM2.5 from a formula a reviewer can recompute."""
    params = load_knowledge().exposure["indoor"]
    height = float(params["room_height_m"]["value"])
    volume = max(room_area_m2, 1.0) * height
    leak = params["air_exchange_per_h"].get(leakiness, params["air_exchange_per_h"]["average"])
    pen = params["penetration"]
    dep = params["deposition_per_h"]
    estimate = _steady(c_out, float(pen["value"]), float(leak["value"]), float(dep["value"]), volume, cadr_m3h)
    samples = [
        _steady(c_out, float(p), float(a), float(k), volume, cadr_m3h)
        for p in (pen["low"], pen["value"], pen["high"])
        for a in (leak["low"], leak["value"], leak["high"])
        for k in (dep["low"], dep["value"], dep["high"])
    ]
    baseline = _steady(c_out, float(pen["value"]), float(leak["value"]), float(dep["value"]), volume, 0)
    low = min([estimate, *samples])
    high = max([estimate, *samples])
    reduction = 0.0 if baseline <= 0 else (baseline - estimate) / baseline * 100
    return IndoorResult(estimate=estimate, low=low, high=high, reduction_pct=reduction, baseline=baseline)


def required_cadr(*, room_area_m2: float) -> float:
    """Why: purifier advice needs a CADR target tied to room volume and the AHAM rule."""
    params = load_knowledge().exposure["indoor"]
    volume = room_area_m2 * float(params["room_height_m"]["value"])
    return float(params["purifier_target_ach"]["value"]) * volume


def _steady(c_out: float, penetration: float, exchange: float, deposition: float, volume: float, cadr: float) -> float:
    denom = exchange + deposition + (max(cadr, 0.0) / volume)
    if denom <= 0:
        return max(c_out, 0.0)
    source = 0.0
    return max(0.0, (penetration * exchange * max(c_out, 0.0) + source / volume) / denom)
