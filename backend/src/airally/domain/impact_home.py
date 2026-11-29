"""Indoor, fuel, respirator, and community estimators."""

from typing import Literal

from airally.domain.impact_shared import ImpactContext, finish, note, percent_norm
from airally.domain.indoor import indoor_pm25, required_cadr
from airally.domain.models import ImpactEstimate
from airally.knowledge.loader import factor, load_knowledge


def respirator(ctx: ImpactContext) -> ImpactEstimate:
    """Why: mask advice uses the assigned protection factor, not the lab filter rating."""
    row = load_knowledge().exposure["respirator"]["fit_adjusted_protection"]
    point, low, high = float(row["value"]) * 100, float(row["low"]) * 100, float(row["high"]) * 100
    text = note(
        ctx.language,
        "Range runs from a conservative community fit up to the OSHA assigned factor.",
        "सीमा सतर्क सामुदायिक फिट से OSHA के निर्धारित कारक तक है।",
    )
    return _percent(ctx, "dose_reduction", point, low, high, "medium", text)


def purifier(ctx: ImpactContext, model: str) -> ImpactEstimate:
    """Why: the purifier percent is the indoor model before and after, including its range."""
    cadr = _cadr(ctx, model)
    after = indoor_pm25(c_out=ctx.pm_now, room_area_m2=ctx.room_area, leakiness=ctx.leakiness, cadr_m3h=cadr)
    baseline = after.baseline
    low = _reduction(baseline, after.high)
    high = _reduction(baseline, after.low)
    text = note(
        ctx.language,
        "Range varies penetration, air exchange, and deposition inside the cited bounds.",
        "सीमा प्रवेश, वायु विनिमय और जमाव को उद्धृत सीमा में बदलती है।",
    )
    return _percent(ctx, "indoor_pm25_reduction", after.reduction_pct, low, high, "medium", text)


def seal(ctx: ImpactContext) -> ImpactEstimate:
    """Why: sealing is a leakiness step, not a promise of a measured percent."""
    base = indoor_pm25(c_out=ctx.pm_now, room_area_m2=ctx.room_area, leakiness=ctx.leakiness, cadr_m3h=0)
    tighter = "tight" if ctx.leakiness != "leaky" else "average"
    sealed = indoor_pm25(c_out=ctx.pm_now, room_area_m2=ctx.room_area, leakiness=tighter, cadr_m3h=0)
    point = _reduction(base.estimate, sealed.estimate)
    row = load_knowledge().exposure["indoor"]["seal_exchange_factor"]
    scale = float(row["value"]) or 1
    low = point * float(row["low"]) / scale
    high = point * float(row["high"]) / scale
    text = note(
        ctx.language,
        "Sealing is modelled as one tighter air-exchange class, with the cited scenario band.",
        "सील करना एक कसी हुई वायु-विनिमय श्रेणी है, उद्धृत परिदृश्य बैंड के साथ।",
    )
    return _percent(ctx, "indoor_pm25_reduction", point, low, high, "low", text)


def fuel(ctx: ImpactContext, model: str) -> ImpactEstimate:
    """Why: fuel advice uses the WHO span and does not invent a carbon factor."""
    key = "cooking_biomass_to_clean_reduction" if model == "fuel_cooking" else "heating_biomass_to_electric_reduction"
    row = factor(load_knowledge().emissions[key])
    point = row.value * 100
    low = float(row.low if row.low is not None else row.value) * 100
    high = float(row.high if row.high is not None else row.value) * 100
    text = note(
        ctx.language,
        "The percent is the centre of the WHO household-fuel span, not a test of this home.",
        "प्रतिशत WHO घरेलू ईंधन सीमा का मध्य है, इस घर की माप नहीं।",
    )
    return _percent(ctx, "indoor_source_reduction", point, low, high, "low", text)


def community(ctx: ImpactContext) -> ImpactEstimate:
    """Why: collective advice shows the scenario size instead of a fake citywide AQI change."""
    count = float(ctx.community_households)
    text = note(
        ctx.language,
        "The count is the scenario size. It is not an estimated change in city AQI.",
        "गिनती परिदृश्य का आकार है। यह शहर के AQI का अनुमान नहीं है।",
    )
    return finish(
        language=ctx.language,
        metric="scenario_households",
        value=count,
        low=count,
        high=count,
        unit="households",
        scope="city_scenario",
        confidence="low",
        normalized=0.25,
        notes=[text],
    )


def qualitative(ctx: ImpactContext) -> ImpactEstimate:
    """Why: when no sourced number exists, the panel says so instead of printing a zero."""
    text = note(
        ctx.language,
        "No single sourced number applies, so this action stays qualitative.",
        "कोई एक उद्धृत अंक नहीं है, इसलिए यह क्रिया गुणात्मक रहती है।",
    )
    return finish(
        language=ctx.language,
        metric="guidance",
        value=None,
        low=None,
        high=None,
        unit="qualitative",
        scope="household_exposure",
        confidence="low",
        normalized=0.35,
        notes=[text],
    )


def _cadr(ctx: ImpactContext, model: str) -> float:
    if model == "indoor_purifier_diy":
        return float(load_knowledge().exposure["indoor"]["corsi_box_cadr_m3h"]["value"])
    if ctx.cadr is not None:
        return ctx.cadr
    return required_cadr(room_area_m2=ctx.room_area)


def _reduction(baseline: float, after: float) -> float:
    if baseline <= 0:
        return 0.0
    return (baseline - after) / baseline * 100


def _percent(
    ctx: ImpactContext,
    metric: str,
    point: float,
    low: float,
    high: float,
    confidence: str,
    text: str,
) -> ImpactEstimate:
    level: Literal["low", "medium"] = "medium" if confidence == "medium" else "low"
    return finish(
        language=ctx.language,
        metric=metric,
        value=point,
        low=low,
        high=high,
        unit="percent",
        scope="household_exposure",
        confidence=level,
        normalized=percent_norm(point),
        notes=[text],
    )
