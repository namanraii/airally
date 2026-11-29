"""Scripted model used by tests and by anyone running without an API key in unit tests."""

import re
from collections.abc import AsyncIterator
from typing import Literal

from pydantic import BaseModel

from airally.ai.base import ChatMessage
from airally.ai.schemas import (
    ChatDecision,
    ChatEvent,
    HouseholdNote,
    PlanNarrative,
    TimeBlockNote,
    ToolSpec,
    WhyItMatters,
)


class FakeLLM:
    """Why: CI proves the narrative rules without spending a model call or hiding a key."""

    def __init__(self, *, mode: str = "ok") -> None:
        self.mode = mode
        self.calls = 0

    async def generate_structured(
        self,
        *,
        system: str,
        user: str,
        schema: type[BaseModel],
        max_output_tokens: int,
        timeout_s: float,
    ) -> BaseModel:
        """Why: the fake follows the same schema the real adapter must return."""
        self.calls += 1
        if self.mode == "down":
            raise TimeoutError("simulated")
        if schema is PlanNarrative:
            return _narrative(user, self.mode)
        if schema is ChatDecision:
            return _chat(user, self.mode)
        raise RuntimeError("unexpected schema")

    def chat_stream(
        self,
        *,
        system: str,
        messages: list[ChatMessage],
        tools: list[ToolSpec],
        max_output_tokens: int,
        timeout_s: float,
    ) -> AsyncIterator[ChatEvent]:
        """Why: the protocol includes streaming even though plans use structured output."""

        async def _gen() -> AsyncIterator[ChatEvent]:
            yield ChatEvent(type="token", text="Use the cleaner window.")
            yield ChatEvent(type="done", text="")

        return _gen()


def _narrative(user: str, mode: str) -> PlanNarrative:
    language: Literal["en", "hi"] = "hi" if "Output language: hi" in user else "en"
    action_id = _first(r"ACTION ([a-z0-9_]+)", user) or "shift_exercise_window"
    group = _first(r"GROUP ([a-z_]+)", user) or "adult"
    if mode == "unknown_action" and "failed validation" not in user:
        action_id = "not_a_real_action"
    summary = _summary(language, mode, user)
    why = f"The change is [[fact:impact.{action_id}.value]] [[fact:impact.{action_id}.unit]]."
    headline = "आज की शांत योजना" if language == "hi" else "A calm plan for today"
    return PlanNarrative(
        headline=headline,
        summary=summary,
        routine_notes=[TimeBlockNote(action_id=action_id, text=_block(language))],
        household_notes=[HouseholdNote(group=_group(group), text=_home(language, group))],
        why_it_matters=[WhyItMatters(action_id=action_id, explanation=why)],
        suggested_followups=[_follow(language)],
        language=language,
    )


def _summary(language: str, mode: str, user: str) -> str:
    if mode in {"stray_once", "always_stray"} and (mode == "always_stray" or "failed validation" not in user):
        return "The index is 48 right now."
    if language == "hi":
        return "योजना साफ समय और घर की सुरक्षा पर टिकी है।"
    return "The plan follows the cleaner window and protects the household."


def _block(language: str) -> str:
    if language == "hi":
        return "इस कदम को योजना के समय पर रखें।"
    return "Keep this step in its planned block."


def _group(value: str) -> Literal["infant", "child", "adult", "older_adult"]:
    if value == "infant":
        return "infant"
    if value == "child":
        return "child"
    if value == "older_adult":
        return "older_adult"
    return "adult"


def _home(language: str, group: str) -> str:
    if language == "hi":
        return "इस सदस्य के लिए बाहरी समय साफ घंटों में रखें।"
    return f"Keep outdoor time in the cleaner hours for the {group}."


def _follow(language: str) -> str:
    return "प्यूरीफायर से क्या बदलेगा?" if language == "hi" else "What does a purifier change?"


def _chat(user: str, mode: str) -> ChatDecision:
    if mode == "always_tool" or ("TOOL_RESULT" not in user and "purifier" in user.lower()):
        return ChatDecision(action="tool", tool_name="simulate_purifier", cadr_m3h=200, room_area_m2=14, leakiness="average")
    if "TOOL_RESULT" in user:
        answer = "Indoor level is [[tool:value]] (range [[tool:low]] to [[tool:high]])."
        return ChatDecision(action="answer", answer=answer)
    if "metro" in user.lower() or "commute" in user.lower():
        return ChatDecision(action="tool", tool_name="compare_commute", mode_a="car", mode_b="bus_metro", km=8, days_per_week=5)
    return ChatDecision(action="answer", answer="Stay with the cleaner window already in your plan.")


def _first(pattern: str, text: str) -> str | None:
    found = re.search(pattern, text)
    return found.group(1) if found else None
