"""Structured outputs. Length limits keep cost, latency, and layout bounded."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class TimeBlockNote(BaseModel):
    """Why: a routine note has to point at a real action id."""

    model_config = ConfigDict(extra="forbid")
    action_id: str
    text: str = Field(max_length=220)


class HouseholdNote(BaseModel):
    """Why: household copy is per age group and never a diagnosis."""

    model_config = ConfigDict(extra="forbid")
    group: Literal["infant", "child", "adult", "older_adult"]
    text: str = Field(max_length=280)


class WhyItMatters(BaseModel):
    """Why: each explanation has to cite an impact slot rather than a fresh number."""

    model_config = ConfigDict(extra="forbid")
    action_id: str
    explanation: str = Field(max_length=320)


class PlanNarrative(BaseModel):
    """Why: the narrative shape is the contract both Gemini and the rule fallback must meet."""

    model_config = ConfigDict(extra="forbid")
    headline: str = Field(max_length=90)
    summary: str = Field(max_length=400)
    routine_notes: list[TimeBlockNote] = Field(default_factory=list, max_length=8)
    household_notes: list[HouseholdNote] = Field(default_factory=list, max_length=4)
    why_it_matters: list[WhyItMatters] = Field(default_factory=list, max_length=5)
    suggested_followups: list[str] = Field(default_factory=list, max_length=4)
    language: Literal["en", "hi"]

    @field_validator("suggested_followups")
    @classmethod
    def _followups(cls, value: list[str]) -> list[str]:
        for item in value:
            if len(item) > 80:
                raise ValueError("followup too long")
        return value


class ChatDecision(BaseModel):
    """Why: chat either calls one known tool or answers, with no free-form tool arguments."""

    model_config = ConfigDict(extra="forbid")
    action: Literal["tool", "answer"]
    tool_name: Literal["simulate_purifier", "compare_commute", "best_window", "explain_term"] | None = None
    answer: str = Field(default="", max_length=600)
    cadr_m3h: float | None = None
    room_area_m2: float | None = None
    leakiness: Literal["tight", "average", "leaky"] | None = None
    mode_a: str | None = Field(default=None, max_length=32)
    mode_b: str | None = Field(default=None, max_length=32)
    km: float | None = None
    days_per_week: int | None = None
    activity: Literal["exercise", "ventilation", "commute"] | None = None
    term: Literal["aqi", "pm25", "inversion", "cadr", "n95"] | None = None


class ToolSpec(BaseModel):
    """Why: the model can see only these four tools, all of them pure functions."""

    name: str
    description: str


class ChatEvent(BaseModel):
    """Why: streaming clients need a tiny typed event, not raw provider chunks."""

    type: Literal["token", "tool", "done", "error"]
    text: str = ""
    tool_name: str = ""
