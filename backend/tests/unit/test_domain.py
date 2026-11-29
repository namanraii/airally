"""Windows, stagnation, exposure, ranking, and predicates."""

from airally.domain.exposure import inhaled_dose
from airally.domain.household import member_sensitivity
from airally.domain.ranking import RankInput, rank_actions
from airally.domain.stagnation import active_weights, smog_trap_hour
from airally.domain.windows import best_and_worst
from airally.knowledge.loader import load_knowledge
from airally.knowledge.predicates import ALLOWED_FIELDS, evaluate


def test_windows_respect_allowed_hours() -> None:
    """Why: a recommended jog must not start in the middle of the night."""
    values = [10.0] * 24
    values[3] = 1.0
    hours = list(range(24))
    labels = [f"{hour:02d}:00" for hour in range(25)]
    best, _ = best_and_worst(values, hours, labels, length=1, allowed=set(range(6, 21)))
    assert best is not None
    assert best.start_index >= 6


def test_stagnation_monotonic_in_wind() -> None:
    """Why: stronger wind must not make the trap score worse."""
    slow = smog_trap_hour(wind_kmh=1, temp_c=5, humidity=90, boundary_layer_m=100)
    fast = smog_trap_hour(wind_kmh=20, temp_c=5, humidity=90, boundary_layer_m=100)
    assert slow is not None and fast is not None
    assert fast <= slow


def test_stagnation_missing_blh_renormalises() -> None:
    """Why: a missing mixing height drops that term and renormalises the other weights."""
    full = active_weights({"low_wind": 0.4, "cold": 0.2, "humidity": 0.15, "shallow_mixing": 0.25})
    reduced = active_weights({"low_wind": 0.4, "cold": 0.2, "humidity": 0.15})
    assert abs(sum(full.values()) - 1) < 1e-9
    assert abs(sum(reduced.values()) - 1) < 1e-9
    assert reduced["low_wind"] > full["low_wind"]
    assert smog_trap_hour(wind_kmh=2, temp_c=6, humidity=80, boundary_layer_m=None) is not None


def test_emission_factors_all_have_sources() -> None:
    """Why: a factor without a source must not ship."""
    emissions = load_knowledge().emissions
    found = _walk(emissions)
    assert found
    assert all(item["source"] and item["status"] == "sourced" for item in found)


def test_no_placeholder_factors_on_release() -> None:
    """Why: placeholder emission numbers are a release blocker, including on main."""
    for item in _walk(load_knowledge().emissions):
        assert item["status"] != "placeholder"


def test_predicates_reject_unknown_fields_and_ops() -> None:
    """Why: the catalogue cannot grow a new field without an explicit whitelist edit."""
    try:
        evaluate({"field": "__import__", "op": "==", "value": 1}, {})
    except ValueError:
        pass
    else:
        raise AssertionError("unknown field was accepted")
    try:
        evaluate({"field": "air.pm25", "op": "eval", "value": 1}, {"air.pm25": 1})
    except ValueError:
        pass
    else:
        raise AssertionError("unknown operator was accepted")


def test_predicates_no_eval() -> None:
    """Why: the interpreter's source must not contain eval or exec."""
    from pathlib import Path

    source = Path(evaluate.__code__.co_filename).read_text(encoding="utf-8")
    assert "eval(" not in source
    assert "exec(" not in source
    assert "air.pm25" in ALLOWED_FIELDS


def test_ranking_diversifies_categories() -> None:
    """Why: the top of the plan must not be eight variants of the same idea."""
    items = [
        RankInput(id=f"indoor-{index}", category="indoor", impact_norm=1, effort=1, cost_band="free")
        for index in range(6)
    ]
    items.append(RankInput(id="mask", category="protection", impact_norm=0.5, effort=1, cost_band="free"))
    weights = {"1": 1.0}
    costs = {"free": 1.0}
    picked = rank_actions(items, effort_weight=weights, cost_penalty=costs, max_per_category=2, limit=8)
    assert sum(1 for item in picked if item.startswith("indoor")) <= 2
    assert "mask" in picked


def test_sensitive_household_boosts_protective_actions() -> None:
    """Why: a respiratory flag should lift a mask above a generic errand."""
    plain = rank_actions(
        [
            RankInput(id="mask", category="protection", impact_norm=0.4, effort=1, cost_band="free", boost=1),
            RankInput(id="errand", category="commute", impact_norm=0.45, effort=1, cost_band="free", boost=1),
        ],
        effort_weight={"1": 1},
        cost_penalty={"free": 1},
        max_per_category=2,
        limit=2,
    )
    boosted = rank_actions(
        [
            RankInput(id="mask", category="protection", impact_norm=0.4, effort=1, cost_band="free", boost=1.5),
            RankInput(id="errand", category="commute", impact_norm=0.45, effort=1, cost_band="free", boost=1),
        ],
        effort_weight={"1": 1},
        cost_penalty={"free": 1},
        max_per_category=2,
        limit=2,
    )
    assert plain[0] == "errand"
    assert boosted[0] == "mask"


def test_dose_falls_as_protection_rises() -> None:
    open_air = inhaled_dose(concentration_ug_m3=100, group="adult", activity="light", hours=1, protection=0)
    masked = inhaled_dose(concentration_ug_m3=100, group="adult", activity="light", hours=1, protection=0.9)
    assert masked < open_air


def test_member_sensitivity_flags() -> None:
    assert member_sensitivity("adult", respiratory=True, heart=False, pregnant=False) == "high"
    assert member_sensitivity("infant", respiratory=False, heart=False, pregnant=False) == "sensitive"
    assert member_sensitivity("adult", respiratory=False, heart=False, pregnant=True) == "sensitive"
    assert member_sensitivity("child", respiratory=False, heart=False, pregnant=True) == "standard"


def _walk(node: object) -> list[dict[str, str]]:
    found: list[dict[str, str]] = []
    if isinstance(node, dict) and "value" in node and "source" in node:
        found.append({"source": str(node["source"]), "status": str(node.get("status", ""))})
    if isinstance(node, dict):
        for value in node.values():
            found.extend(_walk(value))
    return found
