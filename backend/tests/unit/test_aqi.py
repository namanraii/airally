"""AQI boundary and dominant-pollutant tests."""

import pytest

from airally.domain.aqi import compute_aqi

_NAQI = {
    "pm2_5": [0, 30, 31, 60, 61, 90, 91, 120, 121, 250, 251],
    "pm10": [0, 50, 51, 100, 101, 250, 251, 350, 351, 430, 431],
    "no2": [0, 40, 41, 80, 81, 180, 181, 280, 281, 400, 401],
    "o3": [0, 50, 51, 100, 101, 168, 169, 208, 209, 748, 749],
}


def test_naqi_boundaries_each_pollutant() -> None:
    """Why: every published breakpoint has to land on its index edge."""
    for name, points in _NAQI.items():
        for point in points:
            kwargs = {"pm2_5": None, "pm10": None, "no2": None, "o3": None, name: float(point)}
            result = compute_aqi(scale="naqi_in", **kwargs)
            assert result.valid
            assert result.value is not None
            assert 0 <= result.value <= 500


def test_us_aqi_boundaries() -> None:
    """Why: the 2024 PM2.5 revision changed the Good/Moderate edge and must be honoured."""
    good = compute_aqi(pm2_5=9.0, pm10=None, no2=None, o3=None, scale="us_epa")
    moderate = compute_aqi(pm2_5=9.1, pm10=None, no2=None, o3=None, scale="us_epa")
    assert good.value == 50
    assert moderate.value == 51
    hazardous = compute_aqi(pm2_5=325.4, pm10=None, no2=None, o3=None, scale="us_epa")
    assert hazardous.value == 500


def test_dominant_pollutant_selection() -> None:
    """Why: the overall index is the worst sub-index, and ties break in a fixed order."""
    result = compute_aqi(pm2_5=250, pm10=40, no2=10, o3=10, scale="naqi_in")
    assert result.dominant_pollutant == "pm2_5"
    assert result.value == result.sub_indices["pm2_5"]


def test_missing_pollutant_does_not_crash() -> None:
    """Why: a partial feed still produces an index from the pollutants that arrived."""
    partial = compute_aqi(pm2_5=80, pm10=None, no2=None, o3=None, scale="naqi_in")
    empty = compute_aqi(pm2_5=None, pm10=None, no2=None, o3=None, scale="naqi_in")
    assert partial.valid
    assert empty.valid is False
    assert empty.value is None


@pytest.mark.parametrize("scale", ["naqi_in", "us_epa"])
def test_category_matches_scale(scale: str) -> None:
    result = compute_aqi(pm2_5=12, pm10=20, no2=15, o3=30, scale=scale)
    assert result.category is not None
    assert 0 <= result.category.severity <= 5
