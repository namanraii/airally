"""Shared result types. Routes and the model both speak these shapes."""

from typing import Literal

from pydantic import BaseModel, Field

Scope = Literal["household_exposure", "emissions", "city_scenario"]
Confidence = Literal["low", "medium", "high"]
Sensitivity = Literal["standard", "sensitive", "high"]
Group = Literal["infant", "child", "adult", "older_adult"]


class Category(BaseModel):
    """Why: colour is applied in the UI. Meaning travels as text, icon, and severity."""

    label: str
    label_hi: str
    label_key: str
    icon: str
    severity: int = Field(ge=0, le=5)


class AqiResult(BaseModel):
    """Why: one object carries the index, the dominant pollutant, and the inputs used."""

    value: int | None
    category: Category | None
    scale: str
    dominant_pollutant: str | None
    sub_indices: dict[str, int]
    concentration_used: dict[str, float]
    valid: bool


class HourPoint(BaseModel):
    """Why: providers normalise upstream rows into one typed hour before any maths."""

    time: str
    hour: int = Field(ge=0, le=23)
    pm2_5: float | None = None
    pm10: float | None = None
    no2: float | None = None
    o3: float | None = None
    wind_kmh: float | None = None
    temp_c: float | None = None
    humidity: float | None = None
    boundary_layer_m: float | None = None


class WindowChoice(BaseModel):
    """Why: a window is a tested span, so the UI does not recompute averages."""

    start: str
    end: str
    start_index: int
    end_index: int
    mean_pm25: float
    pct_vs_daily: float


class StagnationResult(BaseModel):
    """Why: the smog-trap score is a labelled heuristic, kept separate from official AQI."""

    index: float | None
    level: Literal["low", "elevated", "high", "unknown"]
    trend: Literal["rising", "flat", "falling", "unknown"]
    hourly_index: list[float]


class IndoorResult(BaseModel):
    """Why: the lab shows a point and a range so uncertainty stays visible."""

    estimate: float
    low: float
    high: float
    reduction_pct: float
    baseline: float


class ImpactEstimate(BaseModel):
    """Why: every recommendation needs a sourced effect, a range, and a scope label."""

    metric: str
    value: float | None
    low: float | None
    high: float | None
    unit: str
    assumptions: list[str]
    confidence: Confidence
    scope: Scope
    normalized: float = 0.0


class MemberView(BaseModel):
    """Why: household cards need a sensitivity tier, not a diagnosis."""

    group: Group
    sensitivity: Sensitivity
    outdoor_limit_severity: int


class TimeBlock(BaseModel):
    """Why: routine blocks point at catalogue ids so the wording cannot invent tasks."""

    start: str
    end: str
    kind: str
    action_ids: list[str]
    label_key: str


class ActionView(BaseModel):
    """Why: the plan, the narrative, and the UI share one action record."""

    id: str
    category: str
    title: str
    steps: list[str]
    cautions: list[str]
    effort: int
    cost_band: str
    impact: ImpactEstimate


class PlanFacts(BaseModel):
    """Why: this is the only fact sheet the language model is allowed to see."""

    location_label: str
    country: str
    scale: str
    aqi_value: int | None
    aqi_category: str
    aqi_severity: int
    dominant_pollutant: str | None
    smog_trap_index: float | None
    smog_trap_level: str
    pm25_trend: str
    pm25_now: float | None
    windows: dict[str, WindowChoice]
    actions: list[ActionView]
    routine_today: list[TimeBlock]
    routine_tomorrow_summary_key: str
    household: list[MemberView]
    confidence_label: str
    series_pm25: list[float]
    series_time: list[str]
    language: Literal["en", "hi"]
