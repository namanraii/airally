"""Check a narrative against the fact sheet before anyone reads it."""

from airally.ai.schemas import PlanNarrative
from airally.ai.slots import SlotError, resolve
from airally.domain.models import PlanFacts


class VerifyError(ValueError):
    """Why: a failed check must be distinct so the advisor can repair once, then stop."""


def verify(narrative: PlanNarrative, facts: PlanFacts, slots: dict[str, str]) -> PlanNarrative:
    """Why: schema success is not enough; action ids and numbers still have to match the engine."""
    if narrative.language != facts.language:
        raise VerifyError("language")
    known = {action.id for action in facts.actions}
    _check_ids(narrative, known)
    _check_why(narrative)
    return narrative.model_copy(
        update={
            "headline": resolve(narrative.headline, slots),
            "summary": resolve(narrative.summary, slots),
            "routine_notes": [
                note.model_copy(update={"text": resolve(note.text, slots)}) for note in narrative.routine_notes
            ],
            "household_notes": [
                note.model_copy(update={"text": resolve(note.text, slots)}) for note in narrative.household_notes
            ],
            "why_it_matters": [
                item.model_copy(update={"explanation": resolve(item.explanation, slots)})
                for item in narrative.why_it_matters
            ],
            "suggested_followups": [resolve(item, slots) for item in narrative.suggested_followups],
        }
    )


def _check_ids(narrative: PlanNarrative, known: set[str]) -> None:
    for note in narrative.routine_notes:
        if note.action_id not in known:
            raise VerifyError(f"unknown action {note.action_id}")
    for item in narrative.why_it_matters:
        if item.action_id not in known:
            raise VerifyError(f"unknown action {item.action_id}")


def _check_why(narrative: PlanNarrative) -> None:
    for item in narrative.why_it_matters:
        if "[[fact:impact." not in item.explanation:
            raise VerifyError("missing impact slot")


def as_slot_error(exc: Exception) -> SlotError | VerifyError:
    """Why: callers treat slot and schema failures as one repair trigger."""
    if isinstance(exc, SlotError | VerifyError):
        return exc
    return VerifyError(exc.__class__.__name__)
