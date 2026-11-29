"""Filter, score, and localise catalogue actions for one household."""

from airally.domain.household import member_sensitivity, outdoor_limit
from airally.domain.impact import estimate_impact
from airally.domain.impact_shared import ImpactContext
from airally.domain.models import ActionView, MemberView, WindowChoice
from airally.domain.ranking import RankInput, rank_actions
from airally.knowledge.loader import load_knowledge
from airally.knowledge.predicates import evaluate
from airally.knowledge.schema import ActionItem
from airally.services.contracts import Profile


def chosen_actions(
    profile: Profile,
    severity: int,
    pm_now: float,
    smog_level: str,
    windows: dict[str, WindowChoice],
    language: str,
    usual_pm: float | None = None,
) -> list[ActionView]:
    """Why: ranking runs only on actions whose predicates match this air and this home."""
    context = _context(profile, severity, pm_now, smog_level)
    matched = [action for action in load_knowledge().actions if evaluate(action.applies_when, context)]
    impact_ctx = _impact_context(profile, pm_now, windows, language, usual_pm if usual_pm is not None else pm_now)
    estimates = {action.id: estimate_impact(action, impact_ctx) for action in matched}
    ranking = load_knowledge().thresholds["ranking"]
    order = rank_actions(
        [
            RankInput(
                id=action.id,
                category=action.category,
                impact_norm=estimates[action.id].normalized,
                effort=action.effort,
                cost_band=action.cost_band,
                boost=_boost(action, profile),
            )
            for action in matched
        ],
        effort_weight={str(key): float(value) for key, value in ranking["effort_weight"].items()},
        cost_penalty={str(key): float(value) for key, value in ranking["cost_penalty"].items()},
        max_per_category=int(ranking["max_per_category_top8"]),
        limit=int(ranking["top_n"]),
    )
    by_id = {action.id: action for action in matched}
    return [_view(by_id[action_id], estimates[action_id], language) for action_id in order]


def members(profile: Profile) -> list[MemberView]:
    """Why: each card shows a sensitivity tier computed from age group and flags."""
    views: list[MemberView] = []
    for member in profile.household:
        sensitivity = member_sensitivity(
            member.group,
            respiratory=member.respiratory,
            heart=member.heart,
            pregnant=member.pregnant,
        )
        views.append(
            MemberView(
                group=member.group,
                sensitivity=sensitivity,
                outdoor_limit_severity=outdoor_limit(sensitivity),
            )
        )
    return views


def ids_by_kind(actions: list[ActionView], catalogue: list[ActionItem]) -> dict[str, list[str]]:
    """Why: routine blocks need ids grouped by the window they belong to."""
    models = {action.id: action.impact_model for action in catalogue}
    grouped: dict[str, list[str]] = {key: [] for key in ("exercise", "ventilation", "commute", "avoid", "protect")}
    for action in actions:
        model = models.get(action.id, "")
        if model == "shift_exercise":
            grouped["exercise"].append(action.id)
        elif model == "shift_ventilation":
            grouped["ventilation"].append(action.id)
        elif model == "shift_commute":
            grouped["commute"].append(action.id)
        elif action.id == "close_windows_peak":
            grouped["avoid"].append(action.id)
        else:
            grouped["protect"].append(action.id)
    return grouped


def _context(profile: Profile, severity: int, pm_now: float, smog_level: str) -> dict[str, object]:
    groups = {member.group for member in profile.household}
    return {
        "air.aqi_severity": severity,
        "air.pm25": pm_now,
        "air.smog_trap_level": smog_level,
        "profile.has_purifier": profile.has_purifier,
        "profile.cooking_fuel": profile.cooking_fuel,
        "profile.heating": profile.heating,
        "profile.commute_mode": profile.commute_mode,
        "profile.commute_km_one_way": profile.commute_km_one_way,
        "profile.budget_band": profile.budget_band,
        "household.has_infant": "infant" in groups,
        "household.has_older_adult": "older_adult" in groups,
        "household.has_respiratory": any(member.respiratory for member in profile.household),
        "household.has_child": "child" in groups,
        "household.has_heart": any(member.heart for member in profile.household),
        "household.has_pregnant": any(member.pregnant and member.group == "adult" for member in profile.household),
    }


def _boost(action: ActionItem, profile: Profile) -> float:
    flags: set[str] = {member.group for member in profile.household}
    if any(member.respiratory for member in profile.household):
        flags.add("respiratory")
    if any(member.heart for member in profile.household):
        flags.add("heart")
    if any(member.pregnant and member.group == "adult" for member in profile.household):
        flags.add("pregnant")
    multipliers = load_knowledge().thresholds["ranking"]["sensitivity_multipliers"]
    matched = [float(multipliers[name]) for name in action.boosts.get("household_has", []) if name in flags]
    return max(matched) if matched else 1.0


def _impact_context(
    profile: Profile,
    pm_now: float,
    windows: dict[str, WindowChoice],
    language: str,
    usual_pm: float,
) -> ImpactContext:
    exercise = windows.get("exercise")
    commute = windows.get("commute")
    return ImpactContext(
        pm_now=pm_now,
        exercise_usual=usual_pm,
        exercise_best=exercise.mean_pm25 if exercise else pm_now,
        commute_usual=pm_now,
        commute_best=commute.mean_pm25 if commute else pm_now,
        group=_lead_group(profile),
        room_area=profile.main_room_area_m2,
        leakiness=profile.leakiness,
        cadr=profile.purifier_cadr_m3h,
        commute_mode=profile.commute_mode,
        commute_km=profile.commute_km_one_way,
        commute_days=profile.commute_days_per_week,
        community_households=20,
        language=language,
    )


def _lead_group(profile: Profile) -> str:
    rank = {"high": 2, "sensitive": 1, "standard": 0}
    best = profile.household[0]
    score = -1
    for member in profile.household:
        sensitivity = member_sensitivity(
            member.group, respiratory=member.respiratory, heart=member.heart, pregnant=member.pregnant
        )
        if rank[sensitivity] > score:
            best = member
            score = rank[sensitivity]
    return best.group


def _view(action: ActionItem, impact: object, language: str) -> ActionView:
    from airally.domain.models import ImpactEstimate

    assert isinstance(impact, ImpactEstimate)
    lang = "hi" if language == "hi" else "en"
    return ActionView(
        id=action.id,
        category=action.category,
        title=str(action.title.get(lang, action.title["en"])),
        steps=list(action.steps.get(lang, action.steps["en"])),
        cautions=list(action.cautions.get(lang, action.cautions["en"])),
        effort=action.effort,
        cost_band=action.cost_band,
        impact=impact,
    )
