"""Request and response contracts. Extra fields are rejected."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from airally.ai.schemas import PlanNarrative
from airally.domain.models import AqiResult, PlanFacts, StagnationResult, WindowChoice

Group = Literal["infant", "child", "adult", "older_adult"]


class HouseholdMember(BaseModel):
    """Why: a member is an age group plus flags, never a name or a free-text note."""

    model_config = ConfigDict(extra="forbid")
    group: Group
    respiratory: bool = False
    heart: bool = False
    pregnant: bool = False


class Profile(BaseModel):
    """Why: the profile is an enum form so the model has no free-text field to inject into."""

    model_config = ConfigDict(extra="forbid")
    household: list[HouseholdMember] = Field(min_length=1, max_length=8)
    home_type: Literal["apartment", "house"]
    leakiness: Literal["tight", "average", "leaky"] = "average"
    main_room_area_m2: float = Field(ge=4, le=80)
    has_purifier: bool = False
    purifier_cadr_m3h: float | None = Field(default=None, ge=20, le=1500)
    cooking_fuel: Literal["lpg_png", "induction", "biomass", "other"]
    heating: Literal["none", "electric", "biomass_coal", "other"]
    commute_mode: Literal["walk", "cycle", "two_wheeler", "car", "bus_metro", "wfh"]
    commute_km_one_way: float = Field(ge=0, le=100)
    commute_days_per_week: int = Field(ge=0, le=7)
    usual_exercise_hour: int | None = Field(default=None, ge=0, le=23)
    budget_band: Literal["free", "low", "medium", "high"]
    goals: set[Literal["exposure", "emissions"]] = Field(min_length=1)


class LocationIn(BaseModel):
    """Why: coordinates are bounded and the label is length-capped before it is stored in a response."""

    model_config = ConfigDict(extra="forbid")
    lat: float = Field(ge=-90, le=90)
    lon: float = Field(ge=-180, le=180)
    label: str = Field(max_length=120)
    country: str = Field(default="", max_length=2)


class PlanRequest(BaseModel):
    """Why: a plan is location plus profile plus language, and nothing else."""

    model_config = ConfigDict(extra="forbid")
    location: LocationIn
    profile: Profile
    language: Literal["en", "hi"] = "en"
    scale: Literal["naqi_in", "us_epa"] | None = None


class PlanMeta(BaseModel):
    """Why: the client can show whether the words came from the model or the rules."""

    narrative_source: Literal["gemini", "rules"]
    data_freshness: Literal["fresh", "stale"]
    data_age_minutes: int
    cache: Literal["hit", "miss"]
    disclaimer: str
    confidence_label: str
    facts_ref: str


class PlanResponse(BaseModel):
    """Why: facts and narrative travel together so the UI never reconciles two payloads."""

    facts: PlanFacts
    narrative: PlanNarrative
    meta: PlanMeta


class AirResponse(BaseModel):
    """Why: the first paint needs air and windows without waiting for the model."""

    aqi: AqiResult
    smog: StagnationResult
    windows: dict[str, WindowChoice]
    series_pm25: list[float]
    series_time: list[str]
    freshness: Literal["fresh", "stale"]
    age_minutes: int
    confidence_label: str
    scale: str
    disclaimer: str


class IndoorRequest(BaseModel):
    """Why: the lab is a pure calculation with the same bounds as the profile form."""

    model_config = ConfigDict(extra="forbid")
    c_out: float = Field(ge=0, le=1000)
    room_area_m2: float = Field(ge=4, le=80)
    leakiness: Literal["tight", "average", "leaky"]
    cadr_m3h: float = Field(ge=0, le=1500)


class CommunityRequest(BaseModel):
    """Why: a community brief needs a type and a size band, not a list of personal names."""

    model_config = ConfigDict(extra="forbid")
    location: LocationIn
    community_type: Literal["apartment_society", "school", "office", "neighbourhood"]
    size_band: Literal["small", "medium", "large"]
    language: Literal["en", "hi"] = "en"
    scale: Literal["naqi_in", "us_epa"] | None = None


class ChatMessageIn(BaseModel):
    """Why: each turn is a role and a short string, capped so history cannot grow without bound."""

    model_config = ConfigDict(extra="forbid")
    role: Literal["user", "assistant"]
    content: str = Field(max_length=500)


class ChatRequest(BaseModel):
    """Why: chat carries a short message plus the numbers the tools need, not a transcript dump."""

    model_config = ConfigDict(extra="forbid")
    message: str = Field(max_length=500)
    language: Literal["en", "hi"] = "en"
    facts_ref: str | None = Field(default=None, max_length=64)
    messages: list[ChatMessageIn] = Field(default_factory=list, max_length=6)
    pm25_now: float | None = Field(default=None, ge=0, le=1000)
    room_area_m2: float = Field(default=14, ge=4, le=80)
    leakiness: Literal["tight", "average", "leaky"] = "average"
    series_pm25: list[float] = Field(default_factory=list, max_length=48)
    commute_mode: Literal["walk", "cycle", "two_wheeler", "car", "bus_metro", "wfh"] = "car"
    commute_km: float = Field(default=0, ge=0, le=100)
    commute_days: int = Field(default=0, ge=0, le=7)
