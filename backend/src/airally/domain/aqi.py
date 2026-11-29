"""Piecewise-linear AQI. Breakpoints stay in YAML so the formula is the only logic here."""

import math

from airally.domain.models import AqiResult, Category
from airally.knowledge.loader import bands_for, load_knowledge
from airally.knowledge.schema import Band

_ORDER = ("pm2_5", "pm10", "no2", "o3")


def compute_aqi(
    *,
    pm2_5: float | None,
    pm10: float | None,
    no2: float | None,
    o3: float | None,
    scale: str,
) -> AqiResult:
    """Why: the index is computed once, in tested code, and never by the language model."""
    tables = load_knowledge().thresholds["aqi"]
    prepared = _prepare(pm2_5, pm10, no2, o3, scale, tables)
    subs = {name: _index_for(name, value, scale, tables) for name, value in prepared.items()}
    if not subs:
        return _empty(scale)
    dominant = min((name for name, _ in subs.items()), key=lambda name: (-subs[name], _ORDER.index(name)))
    value = max(subs.values())
    return AqiResult(
        value=value,
        category=_category(value, scale, tables),
        scale=scale,
        dominant_pollutant=dominant,
        sub_indices=subs,
        concentration_used=prepared,
        valid=True,
    )


def sub_index(concentration: float, bands: list[Band]) -> int:
    """Why: one interpolator serves every pollutant and both official scales."""
    for band in bands:
        if band.c_lo <= concentration <= band.c_hi:
            return _interp(concentration, band)
    for prev, nxt in zip(bands, bands[1:], strict=False):
        if prev.c_hi < concentration < nxt.c_lo:
            return _interp(nxt.c_lo, nxt)
    if concentration > bands[-1].c_hi:
        return int(bands[-1].i_hi)
    return int(bands[0].i_lo)


def _prepare(
    pm2_5: float | None,
    pm10: float | None,
    no2: float | None,
    o3: float | None,
    scale: str,
    tables: dict[str, object],
) -> dict[str, float]:
    raw = {"pm2_5": pm2_5, "pm10": pm10, "no2": no2, "o3": o3}
    ready = {key: value for key, value in raw.items() if value is not None and value >= 0}
    if scale != "us_epa":
        return ready
    return _to_us_units(ready, tables)


def _to_us_units(raw: dict[str, float], tables: dict[str, object]) -> dict[str, float]:
    block = tables["us_epa"]
    assert isinstance(block, dict)
    gas = block["gas_conversion"]
    trunc = block["truncate"]
    out: dict[str, float] = {}
    if "pm2_5" in raw:
        out["pm2_5"] = _truncate(raw["pm2_5"], int(trunc["pm2_5"]))
    if "pm10" in raw:
        out["pm10"] = _truncate(raw["pm10"], int(trunc["pm10"]))
    if "no2" in raw:
        ppb = raw["no2"] * float(gas["molar_volume_l"]) / float(gas["no2_molecular_weight"])
        out["no2"] = _truncate(ppb, int(trunc["no2_ppb"]))
    if "o3" in raw:
        ppm = raw["o3"] * float(gas["molar_volume_l"]) / (float(gas["o3_molecular_weight"]) * 1000)
        out["o3"] = _truncate(ppm, int(trunc["o3_ppm"]))
    return out


def _index_for(name: str, value: float, scale: str, tables: dict[str, object]) -> int:
    block = tables[scale]
    assert isinstance(block, dict)
    key = {"no2": "no2_ppb", "o3": "o3_ppm"}.get(name, name) if scale == "us_epa" else name
    return sub_index(value, bands_for(block[key]))


def _interp(concentration: float, band: Band) -> int:
    span = band.c_hi - band.c_lo
    raw = band.i_lo if span == 0 else (band.i_hi - band.i_lo) / span * (concentration - band.c_lo) + band.i_lo
    return int(max(0, min(500, round(raw))))


def _truncate(value: float, decimals: int) -> float:
    factor = 10**decimals
    return float(math.trunc(value * factor) / factor)


def _category(value: int, scale: str, tables: dict[str, object]) -> Category:
    cuts = tables["severity_ladder"]
    assert isinstance(cuts, dict)
    severity = _severity(value, list(cuts[scale]))
    rows = tables["categories"]
    assert isinstance(rows, dict)
    row = rows[scale][severity]
    return Category(
        label=row["en"],
        label_hi=row["hi"],
        label_key=row["key"],
        icon=row["icon"],
        severity=int(row["severity"]),
    )


def _severity(value: int, cuts: list[int]) -> int:
    for index, cut in enumerate(cuts):
        if value <= cut:
            return index
    return len(cuts)


def _empty(scale: str) -> AqiResult:
    return AqiResult(
        value=None,
        category=None,
        scale=scale,
        dominant_pollutant=None,
        sub_indices={},
        concentration_used={},
        valid=False,
    )
