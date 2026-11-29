"""Rule-based narrative. Same schema as the model, with numbers only in slots."""

from airally.ai.schemas import HouseholdNote, PlanNarrative, TimeBlockNote, WhyItMatters
from airally.ai.slots import resolve
from airally.domain.models import PlanFacts

_COPY = {
    "en": {
        "headline": "A calmer plan for [[fact:aqi.category]] air",
        "summary": "The engine ranked a few actions for [[fact:location.label]]. Follow the cleaner windows and the household notes.",
        "block": "Use this block as planned. It is tied to [[fact:aqi.category]] air.",
        "why": "This changes the measured result by [[fact:impact.{id}.value]] [[fact:impact.{id}.unit]].",
        "home": {
            "infant": "Keep the infant in the cleaner room during the dirtiest hours.",
            "child": "Move outdoor play into the cleaner window.",
            "adult": "Keep essential trips short and use the cleaner hours.",
            "older_adult": "Prefer the cleaner room and shorter outdoor time.",
        },
        "follow": ["What changes if I use a purifier?", "When is the cleaner window?"],
    },
    "hi": {
        "headline": "[[fact:aqi.category]] हवा के लिए आज की योजना",
        "summary": "इंजन ने [[fact:location.label]] के लिए कुछ कदम चुने हैं। साफ समय और घर के नोट देखें।",
        "block": "इस समय को योजना के अनुसार रखें। यह [[fact:aqi.category]] हवा से जुड़ा है।",
        "why": "इसका असर [[fact:impact.{id}.value]] [[fact:impact.{id}.unit]] है।",
        "home": {
            "infant": "सबसे गंदे घंटों में शिशु को साफ कमरे में रखें।",
            "child": "बच्चों का बाहरी खेल साफ समय में रखें।",
            "adult": "ज़रूरी बाहर निकलना छोटा रखें और साफ घंटे चुनें।",
            "older_adult": "साफ कमरा और कम बाहरी समय बेहतर है।",
        },
        "follow": ["प्यूरीफायर से क्या बदलता है?", "साफ समय कब है?"],
    },
}


def fallback_narrative(facts: PlanFacts, slots: dict[str, str]) -> PlanNarrative:
    """Why: a model failure must still return a complete plan, not an error page."""
    copy = _COPY["hi" if facts.language == "hi" else "en"]
    narrative = PlanNarrative(
        headline=str(copy["headline"]),
        summary=str(copy["summary"]),
        routine_notes=_blocks(facts, str(copy["block"])),
        household_notes=_homes(facts, _string_map(copy["home"])),
        why_it_matters=_whys(facts, str(copy["why"])),
        suggested_followups=_strings(copy["follow"]),
        language=facts.language,
    )
    return _resolve_all(narrative, slots)


def _blocks(facts: PlanFacts, template: str) -> list[TimeBlockNote]:
    notes: list[TimeBlockNote] = []
    for block in facts.routine_today:
        if not block.action_ids:
            continue
        notes.append(TimeBlockNote(action_id=block.action_ids[0], text=template))
        if len(notes) == 8:
            break
    return notes


def _homes(facts: PlanFacts, lines: dict[str, str]) -> list[HouseholdNote]:
    seen: list[str] = []
    notes: list[HouseholdNote] = []
    for member in facts.household:
        if member.group in seen:
            continue
        seen.append(member.group)
        notes.append(HouseholdNote(group=member.group, text=lines[member.group]))
    return notes[:4]


def _string_map(value: object) -> dict[str, str]:
    if not isinstance(value, dict):
        return {}
    return {str(key): str(item) for key, item in value.items()}


def _strings(value: object) -> list[str]:
    if not isinstance(value, list):
        return []
    return [str(item) for item in value]


def _whys(facts: PlanFacts, template: str) -> list[WhyItMatters]:
    rows: list[WhyItMatters] = []
    for action in facts.actions[:5]:
        rows.append(WhyItMatters(action_id=action.id, explanation=template.format(id=action.id)))
    return rows


def _resolve_all(narrative: PlanNarrative, slots: dict[str, str]) -> PlanNarrative:
    return narrative.model_copy(
        update={
            "headline": resolve(narrative.headline, slots),
            "summary": resolve(narrative.summary, slots),
            "routine_notes": [note.model_copy(update={"text": resolve(note.text, slots)}) for note in narrative.routine_notes],
            "why_it_matters": [
                item.model_copy(update={"explanation": resolve(item.explanation, slots)}) for item in narrative.why_it_matters
            ],
        }
    )
