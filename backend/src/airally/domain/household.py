"""Map a household member to a sensitivity tier. Flags are never stored."""

from airally.domain.models import Group, Sensitivity
from airally.knowledge.loader import load_knowledge


def member_sensitivity(
    group: Group,
    *,
    respiratory: bool,
    heart: bool,
    pregnant: bool,
) -> Sensitivity:
    """Why: guidance gets stricter for higher sensitivity without the app diagnosing anyone."""
    if respiratory or heart:
        return "high"
    if group in {"infant", "older_adult"}:
        return "sensitive"
    if group == "adult" and pregnant:
        return "sensitive"
    return "standard"


def outdoor_limit(sensitivity: Sensitivity) -> int:
    """Why: sensitive people are asked to limit outdoor time one band earlier."""
    base = int(load_knowledge().thresholds["outdoor_limit_severity"])
    shift = int(load_knowledge().thresholds["sensitivity_shift"][sensitivity])
    return max(0, base - shift)
