"""Place selected actions onto today's windows. Blocks cite action ids, they do not invent tasks."""

from airally.domain.models import TimeBlock, WindowChoice


def build_routine(
    *,
    exercise: WindowChoice | None,
    ventilation: WindowChoice | None,
    commute: WindowChoice | None,
    avoid: WindowChoice | None,
    action_ids: dict[str, list[str]],
) -> list[TimeBlock]:
    """Why: the hour-by-hour plan is assembled from windows the engine already ranked."""
    blocks = [
        _block(ventilation, "ventilation", action_ids),
        _block(exercise, "exercise", action_ids),
        _block(commute, "commute", action_ids),
        _block(avoid, "avoid", action_ids),
        _all_day(action_ids.get("protect", [])),
    ]
    present = [block for block in blocks if block is not None]
    return sorted(present, key=lambda block: (block.start, block.kind))


def _block(window: WindowChoice | None, kind: str, action_ids: dict[str, list[str]]) -> TimeBlock | None:
    if window is None:
        return None
    return TimeBlock(
        start=window.start,
        end=window.end,
        kind=kind,
        action_ids=action_ids.get(kind, [])[:2],
        label_key=kind,
    )


def _all_day(action_ids: list[str]) -> TimeBlock | None:
    if not action_ids:
        return None
    return TimeBlock(
        start="06:00",
        end="21:00",
        kind="protect",
        action_ids=action_ids[:2],
        label_key="protect",
    )
