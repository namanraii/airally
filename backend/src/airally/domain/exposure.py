"""Inhaled dose. Rates come from the Exposure Factors Handbook table, not from guesses."""

from airally.knowledge.loader import load_knowledge


def inhaled_dose(
    *,
    concentration_ug_m3: float,
    group: str,
    activity: str,
    hours: float,
    protection: float = 0.0,
) -> float:
    """Why: impact percents need a dose, and the dose must use a cited breathing rate."""
    rate = breathing_rate(group, activity)
    kept = 1 - min(1.0, max(0.0, protection))
    return max(0.0, concentration_ug_m3) * rate * max(0.0, hours) * kept


def breathing_rate(group: str, activity: str) -> float:
    """Why: age and effort change intake, so one adult-rest number would mislead."""
    table = load_knowledge().exposure["inhalation_m3_per_h"]
    group_row = table.get(group, table["adult"])
    activity_row = group_row.get(activity, group_row["light"])
    return float(activity_row["value"])
