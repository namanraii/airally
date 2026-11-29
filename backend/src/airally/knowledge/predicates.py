"""Safe predicate interpreter. It never calls eval or exec."""

import operator
from typing import Any, cast


def _contains(left: object, right: object) -> bool:
    """Why: membership is the only operator that is not a builtin comparison."""
    if isinstance(right, list | tuple | set | str):
        return left in cast(Any, right)
    return False


_OPS = {
    "==": operator.eq,
    "!=": operator.ne,
    ">=": operator.ge,
    "<=": operator.le,
    ">": operator.gt,
    "<": operator.lt,
    "in": _contains,
}

ALLOWED_FIELDS = frozenset(
    {
        "air.aqi_severity",
        "air.pm25",
        "air.smog_trap_level",
        "profile.has_purifier",
        "profile.cooking_fuel",
        "profile.heating",
        "profile.commute_mode",
        "profile.commute_km_one_way",
        "profile.budget_band",
        "household.has_infant",
        "household.has_older_adult",
        "household.has_respiratory",
        "household.has_child",
        "household.has_heart",
        "household.has_pregnant",
    }
)


def validate_tree(node: dict[str, Any]) -> None:
    """Why: bad predicates must fail at startup, before any request can hit them."""
    _walk(node)


def evaluate(node: dict[str, Any], context: dict[str, Any]) -> bool:
    """Why: actions stay data, so a catalogue edit cannot become code execution."""
    return _walk(node, context)


def _walk(node: dict[str, Any], context: dict[str, Any] | None = None) -> bool:
    if not isinstance(node, dict):
        raise ValueError("Predicate node must be an object")
    if "all" in node:
        return all(_walk(child, context) for child in node["all"])
    if "any" in node:
        return any(_walk(child, context) for child in node["any"])
    if "not" in node:
        return not _walk(node["not"], context)
    field, op = node["field"], node["op"]
    if field not in ALLOWED_FIELDS or op not in _OPS:
        raise ValueError(f"Disallowed predicate: {field} {op}")
    if context is None:
        return True
    return bool(_OPS[op](context[field], node["value"]))
