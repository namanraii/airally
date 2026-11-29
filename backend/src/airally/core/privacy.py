"""Coordinate coarsening. Exact points never become cache keys or upstream queries."""


def round_coord(value: float) -> float:
    """Why: two decimal places are about a kilometre, which is enough for a city forecast."""
    return round(value, 2)


def clean_text(value: str, limit: int) -> str:
    """Why: labels from other services can carry control characters and must be bounded."""
    cleaned = "".join(char for char in value if char.isprintable())
    return cleaned.strip()[:limit]
