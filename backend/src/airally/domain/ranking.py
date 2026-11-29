"""Rank catalogue actions, then cap how many of one category can lead the list."""

from pydantic import BaseModel


class RankInput(BaseModel):
    """Why: ranking sees scores only, so it cannot reach into the network or the model."""

    id: str
    category: str
    impact_norm: float
    effort: int
    cost_band: str
    boost: float = 1


def rank_actions(
    items: list[RankInput],
    *,
    effort_weight: dict[str, float],
    cost_penalty: dict[str, float],
    max_per_category: int,
    limit: int,
) -> list[str]:
    """Why: a deterministic order lets tests prove that sensitive homes see protective actions first."""
    ordered = sorted(items, key=lambda item: (-_score(item, effort_weight, cost_penalty), item.id))
    return _diversify(ordered, max_per_category, limit)


def _score(item: RankInput, effort_weight: dict[str, float], cost_penalty: dict[str, float]) -> float:
    effort = float(effort_weight.get(str(item.effort), 1))
    cost = float(cost_penalty.get(item.cost_band, 1))
    return (max(item.impact_norm, 0) * max(item.boost, 0)) / (effort * cost)


def _diversify(ordered: list[RankInput], max_per_category: int, limit: int) -> list[str]:
    picked: list[str] = []
    counts: dict[str, int] = {}
    for item in ordered:
        if counts.get(item.category, 0) >= max_per_category:
            continue
        picked.append(item.id)
        counts[item.category] = counts.get(item.category, 0) + 1
        if len(picked) >= limit:
            break
    return picked
