"""Load and validate YAML at startup. Request handlers never parse knowledge files."""

from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml

from airally.knowledge.predicates import validate_tree
from airally.knowledge.schema import ActionItem, Band, Factor, Knowledge

_DIR = Path(__file__).parent
_MODELS = {
    "shift_exercise",
    "shift_ventilation",
    "shift_commute",
    "indoor_purifier",
    "indoor_purifier_diy",
    "indoor_seal",
    "respirator",
    "commute_change",
    "fuel_cooking",
    "fuel_heating",
    "qualitative",
    "community",
}


def load_knowledge() -> Knowledge:
    """Why: a cached, validated catalogue makes every later number traceable."""
    return _cached()


@lru_cache(maxsize=1)
def _cached() -> Knowledge:
    thresholds = _read("thresholds.yaml")
    exposure = _read("exposure_factors.yaml")
    emissions = _read("emission_factors.yaml")
    actions = [ActionItem.model_validate(row) for row in _read("actions.yaml")]
    _check_factors(exposure)
    _check_factors(emissions)
    _check_actions(actions)
    _check_bands(thresholds)
    return Knowledge(
        thresholds=thresholds,
        exposure=exposure,
        emissions=emissions,
        actions=actions,
    )


def _read(name: str) -> Any:
    with (_DIR / name).open(encoding="utf-8") as handle:
        data = yaml.safe_load(handle)
    if data is None:
        raise ValueError(f"Empty knowledge file: {name}")
    return data


def _check_factors(node: Any) -> None:
    if isinstance(node, dict) and "value" in node and "source" in node:
        Factor.model_validate(
            {
                "value": node["value"],
                "source": node["source"],
                "year": node.get("year", 0),
                "status": node.get("status", "sourced"),
                "low": node.get("low"),
                "high": node.get("high"),
                "unit": node.get("unit", ""),
                "notes": node.get("notes", ""),
            }
        )
    if isinstance(node, dict):
        for value in node.values():
            _check_factors(value)


def _check_actions(actions: list[ActionItem]) -> None:
    seen: set[str] = set()
    for action in actions:
        if action.id in seen:
            raise ValueError(f"Duplicate action id: {action.id}")
        seen.add(action.id)
        if action.impact_model not in _MODELS:
            raise ValueError(f"Unknown impact model on {action.id}")
        validate_tree(action.applies_when)
        if not action.evidence.get("sources"):
            raise ValueError(f"Action {action.id} is missing sources")


def _check_bands(thresholds: dict[str, Any]) -> None:
    for scale in ("naqi_in", "us_epa"):
        block = thresholds["aqi"][scale]
        for _key, rows in block.items():
            if not isinstance(rows, list) or not rows or not isinstance(rows[0], list):
                continue
            for row in rows:
                Band(c_lo=row[0], c_hi=row[1], i_lo=row[2], i_hi=row[3])


def bands_for(rows: list[list[float]]) -> list[Band]:
    """Why: callers interpolate typed bands instead of raw nested lists."""
    return [Band(c_lo=row[0], c_hi=row[1], i_lo=row[2], i_hi=row[3]) for row in rows]


def factor(block: dict[str, Any]) -> Factor:
    """Why: impact code reads a sourced factor instead of a bare float."""
    return Factor.model_validate(
        {
            "value": block["value"],
            "source": block["source"],
            "year": block.get("year", 0),
            "status": block.get("status", "sourced"),
            "low": block.get("low"),
            "high": block.get("high"),
            "unit": str(block.get("unit", "")),
            "notes": str(block.get("notes", "")),
        }
    )
