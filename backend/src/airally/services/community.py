"""One-page community brief. Numbers come from the engine; the notice uses slots."""

from pydantic import BaseModel, ConfigDict

from airally.ai.slots import flatten_facts, resolve
from airally.knowledge.loader import factor, load_knowledge
from airally.services.contracts import CommunityRequest, HouseholdMember, Profile
from airally.services.runtime import Services


class LadderRung(BaseModel):
    """Why: the notice board needs one plain action for each official AQI band."""

    model_config = ConfigDict(extra="forbid")
    severity: int
    label: str
    action: str


class CommunityAction(BaseModel):
    """Why: collective actions keep the same impact card shape as the household plan."""

    id: str
    title: str
    impact_value: float | None
    impact_unit: str
    assumptions: list[str]


class CommunityBrief(BaseModel):
    """Why: the printable page is one validated object, in both languages."""

    model_config = ConfigDict(extra="forbid")
    title: str
    community_type: str
    threshold_ladder: list[LadderRung]
    collective_actions: list[CommunityAction]
    notice_en: str
    notice_hi: str
    caveat: str
    narrative_source: str
    aqi_category: str


async def build_brief(services: Services, request: CommunityRequest) -> CommunityBrief:
    """Why: a society or school gets a threshold ladder and a scenario, not a chatbot transcript."""
    from airally.services.contracts import PlanRequest

    profile = _shell_profile()
    plan = await services.plan(
        PlanRequest(
            location=request.location,
            profile=profile,
            language=request.language,
            scale=request.scale,
        )
    )
    households = int(factor(load_knowledge().emissions["community_size_households"][request.size_band]).value)
    actions = [
        CommunityAction(
            id=action.id,
            title=action.title,
            impact_value=households if action.impact.scope == "city_scenario" else action.impact.value,
            impact_unit="households" if action.impact.scope == "city_scenario" else action.impact.unit,
            assumptions=action.impact.assumptions,
        )
        for action in plan.facts.actions
        if action.category == "community"
    ]
    if len(actions) < 5:
        actions.extend(_extra(plan.facts, request.language, households))
    slots = flatten_facts(plan.facts)
    return CommunityBrief(
        title=_title(request),
        community_type=request.community_type,
        threshold_ladder=_ladder(request.language, plan.facts.scale),
        collective_actions=actions[:5],
        notice_en=resolve("Air is [[fact:aqi.category]]. Use the ladder and the five actions.", slots),
        notice_hi=resolve("हवा [[fact:aqi.category]] है। सीढ़ी और पाँच कदम अपनाएँ।", slots),
        caveat=_caveat(request.language, households),
        narrative_source=plan.meta.narrative_source,
        aqi_category=plan.facts.aqi_category,
    )


def _shell_profile() -> Profile:
    return Profile(
        household=[HouseholdMember(group="adult"), HouseholdMember(group="child")],
        home_type="apartment",
        main_room_area_m2=14,
        cooking_fuel="lpg_png",
        heating="none",
        commute_mode="two_wheeler",
        commute_km_one_way=8,
        commute_days_per_week=5,
        budget_band="low",
        goals={"exposure"},
    )


def _ladder(language: str, scale: str) -> list[LadderRung]:
    rows = load_knowledge().thresholds["aqi"]["categories"][scale]
    advice = {
        0: ("Enjoy outdoor time.", "बाहरी समय का आनंद लें।"),
        1: ("Sensitive people take it easy.", "संवेदनशील लोग हल्का रखें।"),
        2: ("Shorten outdoor play.", "बाहरी खेल छोटा करें।"),
        3: ("Move sport indoors.", "खेल अंदर ले जाएँ।"),
        4: ("Cancel outdoor events.", "बाहरी कार्यक्रम टालें।"),
        5: ("Stay indoors and share this notice.", "अंदर रहें और यह नोटिस बाँटें।"),
    }
    return [
        LadderRung(
            severity=int(row["severity"]),
            label=str(row["hi"] if language == "hi" else row["en"]),
            action=advice[int(row["severity"])][1 if language == "hi" else 0],
        )
        for row in rows
    ]


def _title(request: CommunityRequest) -> str:
    if request.language == "hi":
        return "सामुदायिक वायु सूचना"
    return "Community air brief"


def _caveat(language: str, households: int) -> str:
    if language == "hi":
        return f"यह {households} घरों का परिदृश्य है। शहर का AQI तभी बदलता है जब बहुत से लोग साथ करें।"
    return f"This is a scenario for {households} households. City AQI changes only with wide participation."


def _extra(facts: object, language: str, households: int) -> list[CommunityAction]:
    del facts
    title = "नोटिस लगाएँ" if language == "hi" else "Post this notice"
    return [
        CommunityAction(
            id="neighbourhood_notice",
            title=title,
            impact_value=float(households),
            impact_unit="households",
            assumptions=[_caveat(language, households)],
        )
    ]
