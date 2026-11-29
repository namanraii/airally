"""Indoor lab. Pure maths, no model call."""

from fastapi import APIRouter

from airally.domain.indoor import indoor_pm25, required_cadr
from airally.services.contracts import IndoorRequest

router = APIRouter()


@router.post("/simulate/indoor")
def simulate(body: IndoorRequest) -> dict[str, float]:
    """Why: the slider has to feel instant, so this route never waits on a network call."""
    result = indoor_pm25(
        c_out=body.c_out,
        room_area_m2=body.room_area_m2,
        leakiness=body.leakiness,
        cadr_m3h=body.cadr_m3h,
    )
    return {
        "estimate": result.estimate,
        "low": result.low,
        "high": result.high,
        "reduction_pct": result.reduction_pct,
        "baseline": result.baseline,
        "suggested_cadr": required_cadr(room_area_m2=body.room_area_m2),
    }
