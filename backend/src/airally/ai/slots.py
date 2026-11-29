"""Resolve [[fact:...]] slots and reject numbers the model wrote itself."""

import re
from typing import Any

from airally.domain.models import PlanFacts

SLOT = re.compile(r"\[\[fact:([a-z0-9_.]+)\]\]")
TOOL_SLOT = re.compile(r"\[\[tool:([a-z0-9_.]+)\]\]")
STRAY_NUMBER = re.compile(r"(?<![\w.])\d{2,}(?:[.,]\d+)?(?![\w.])")


class SlotError(ValueError):
    """Why: a narrative that invents a fact or a number must not reach the household."""


def resolve(text: str, facts: dict[str, Any]) -> str:
    """Why: every computed number the reader sees is substituted from tested code."""

    def _sub(match: re.Match[str]) -> str:
        path = match.group(1)
        if path not in facts:
            raise SlotError(f"Unknown fact slot: {path}")
        return str(facts[path])

    if STRAY_NUMBER.search(SLOT.sub("", text)):
        found = STRAY_NUMBER.search(SLOT.sub("", text))
        token = found.group(0) if found else ""
        raise SlotError(f"Model wrote its own number: {token}")
    return SLOT.sub(_sub, text)


def resolve_tool(text: str, values: dict[str, Any]) -> str:
    """Why: tool results are inserted the same way, so chat cannot invent a dose."""

    def _sub(match: re.Match[str]) -> str:
        path = match.group(1)
        if path not in values:
            raise SlotError(f"Unknown tool slot: {path}")
        return str(values[path])

    if STRAY_NUMBER.search(TOOL_SLOT.sub("", text)):
        raise SlotError("Model wrote its own number")
    return TOOL_SLOT.sub(_sub, text)


def flatten_facts(facts: PlanFacts) -> dict[str, str]:
    """Why: the model sees short human strings, already rounded, instead of raw floats."""
    data: dict[str, str] = {
        "aqi.value": _num(facts.aqi_value),
        "aqi.category": facts.aqi_category,
        "aqi.dominant": facts.dominant_pollutant or "PM",
        "smog.level": facts.smog_trap_level,
        "location.label": facts.location_label,
        "trend.pm25": facts.pm25_trend,
    }
    for key, window in facts.windows.items():
        data[f"window.{key}.start"] = window.start
        data[f"window.{key}.end"] = window.end
        data[f"window.{key}.mean"] = _num(window.mean_pm25)
        data[f"window.{key}.pct"] = _num(window.pct_vs_daily)
    for action in facts.actions:
        _impact_slots(data, action.id, action.impact.value, action.impact.low, action.impact.high, action.impact.unit)
    exercise = data.get("impact.shift_exercise_window.value")
    if exercise is not None:
        data["impact.shift_exercise.value"] = exercise
    return data


def _impact_slots(
    data: dict[str, str],
    action_id: str,
    value: float | None,
    low: float | None,
    high: float | None,
    unit: str,
) -> None:
    missing = "a qualitative change"
    data[f"impact.{action_id}.value"] = missing if value is None else _num(value)
    data[f"impact.{action_id}.low"] = missing if low is None else _num(low)
    data[f"impact.{action_id}.high"] = missing if high is None else _num(high)
    data[f"impact.{action_id}.unit"] = unit


def _num(value: float | int | None) -> str:
    if value is None:
        return "0"
    return str(int(round(float(value))))
