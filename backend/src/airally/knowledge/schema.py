"""Pydantic shapes for the YAML knowledge base."""

from typing import Any, Literal

from pydantic import BaseModel, Field


class Band(BaseModel):
    """Why: breakpoint rows stay typed so a bad YAML edit fails before a request."""

    c_lo: float
    c_hi: float
    i_lo: float
    i_hi: float


class Factor(BaseModel):
    """Why: a number without a source is not allowed into the engine."""

    value: float
    source: str = Field(min_length=8)
    year: int
    status: Literal["sourced"]
    low: float | None = None
    high: float | None = None
    unit: str = ""
    notes: str = ""


class CategoryRow(BaseModel):
    """Why: category meaning is data, so both languages and the icon travel together."""

    severity: int
    key: str
    icon: str
    en: str
    hi: str


class ActionItem(BaseModel):
    """Why: the catalogue is validated once, then treated as trusted data."""

    id: str
    category: str
    title: dict[str, str]
    applies_when: dict[str, Any]
    boosts: dict[str, list[str]]
    effort: int = Field(ge=1, le=3)
    cost_band: Literal["free", "low", "medium", "high"]
    impact_model: str
    steps: dict[str, list[str]]
    cautions: dict[str, list[str]]
    evidence: dict[str, Any]
    to_mode: str | None = None


class Knowledge(BaseModel):
    """Why: services receive one object instead of opening YAML themselves."""

    thresholds: dict[str, Any]
    exposure: dict[str, Any]
    emissions: dict[str, Any]
    actions: list[ActionItem]
