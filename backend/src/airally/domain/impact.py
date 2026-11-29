"""Dispatch each catalogue action to the estimator that matches its impact model."""

from airally.domain.exposure import inhaled_dose
from airally.domain.impact_home import community, fuel, purifier, qualitative, respirator, seal
from airally.domain.impact_shared import ImpactContext, finish, note, percent_norm
from airally.domain.models import ImpactEstimate
from airally.knowledge.loader import load_knowledge
from airally.knowledge.schema import ActionItem


def estimate_impact(action: ActionItem, ctx: ImpactContext) -> ImpactEstimate:
    """Why: the panel only shows an effect the matching estimator knows how to defend."""
    model = action.impact_model
    if model == "shift_exercise":
        return _shift(ctx, ctx.exercise_usual, ctx.exercise_best, "vigorous", 1.0)
    if model == "shift_ventilation":
        return _shift(ctx, ctx.pm_now, ctx.exercise_best, "rest", 0.25)
    if model == "shift_commute":
        return _shift(ctx, ctx.commute_usual, ctx.commute_best, "light", 1.0)
    if model == "respirator":
        return respirator(ctx)
    if model in {"indoor_purifier", "indoor_purifier_diy"}:
        return purifier(ctx, model)
    if model == "indoor_seal":
        return seal(ctx)
    if model == "commute_change":
        from airally.domain.impact_travel import commute_change

        return commute_change(ctx, action.to_mode or "bus_metro")
    if model in {"fuel_cooking", "fuel_heating"}:
        return fuel(ctx, model)
    if model == "community":
        return community(ctx)
    return qualitative(ctx)


def _shift(ctx: ImpactContext, usual: float, best: float, activity: str, hours: float) -> ImpactEstimate:
    point = _pct(usual, best, ctx.group, activity, hours)
    delta = float(load_knowledge().thresholds["stagnation"]["trend_half_delta_ug"])
    low = _pct(usual, best + delta, ctx.group, activity, hours)
    high = _pct(usual, max(0.0, best - delta), ctx.group, activity, hours)
    text = note(
        ctx.language,
        "Range moves the cleaner hour by the trend threshold in the heuristic settings.",
        "सीमा साफ घंटे को रुझान की सीमा तक हिलाती है।",
    )
    return finish(
        language=ctx.language,
        metric="dose_reduction",
        value=point,
        low=low,
        high=high,
        unit="percent",
        scope="household_exposure",
        confidence="medium",
        normalized=percent_norm(point),
        notes=[text],
    )


def _pct(usual: float, best: float, group: str, activity: str, hours: float) -> float:
    usual_dose = inhaled_dose(concentration_ug_m3=usual, group=group, activity=activity, hours=hours)
    best_dose = inhaled_dose(concentration_ug_m3=best, group=group, activity=activity, hours=hours)
    if usual_dose <= 0:
        return 0.0
    return (usual_dose - best_dose) / usual_dose * 100
