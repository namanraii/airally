"""Best and worst outdoor windows, using prefix sums so the scan stays linear."""

from airally.domain.models import WindowChoice


def best_and_worst(
    values: list[float],
    hours: list[int],
    labels: list[str],
    *,
    length: int,
    allowed: set[int] | None = None,
) -> tuple[WindowChoice | None, WindowChoice | None]:
    """Why: the plan recommends a span only when its mean is the best eligible span."""
    if length <= 0 or len(values) < length:
        return None, None
    means = _means(values, length)
    daily = sum(values) / len(values) if values else 0.0
    eligible = [i for i in range(len(means)) if _allowed(hours, i, length, allowed)]
    if not eligible:
        return None, None
    best_i = min(eligible, key=lambda i: (means[i], i))
    worst_i = max(eligible, key=lambda i: (means[i], i))
    return (
        _choice(best_i, length, means, daily, labels),
        _choice(worst_i, length, means, daily, labels),
    )


def _means(values: list[float], length: int) -> list[float]:
    prefix = [0.0]
    for value in values:
        prefix.append(prefix[-1] + value)
    return [(prefix[i + length] - prefix[i]) / length for i in range(len(values) - length + 1)]


def _allowed(hours: list[int], start: int, length: int, allowed: set[int] | None) -> bool:
    if allowed is None:
        return True
    return all(hours[start + offset] in allowed for offset in range(length))


def _choice(
    start: int,
    length: int,
    means: list[float],
    daily: float,
    labels: list[str],
) -> WindowChoice:
    end_index = start + length - 1
    pct = 0.0 if daily == 0 else (daily - means[start]) / daily * 100
    end_label = labels[start + length] if start + length < len(labels) else labels[end_index]
    return WindowChoice(
        start=labels[start],
        end=end_label,
        start_index=start,
        end_index=end_index,
        mean_pm25=means[start],
        pct_vs_daily=pct,
    )
