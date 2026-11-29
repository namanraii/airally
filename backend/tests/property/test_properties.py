"""Hypothesis properties for the maths that the impact panel depends on."""

from hypothesis import given, settings
from hypothesis import strategies as st

from airally.domain.aqi import compute_aqi
from airally.domain.exposure import inhaled_dose
from airally.domain.indoor import indoor_pm25
from airally.domain.ranking import RankInput, rank_actions
from airally.domain.stagnation import smog_trap_hour
from airally.domain.windows import best_and_worst

_NUM = st.floats(min_value=0, max_value=400, allow_nan=False, allow_infinity=False)


@given(low=_NUM, extra=st.floats(min_value=0, max_value=200, allow_nan=False, allow_infinity=False))
@settings(max_examples=30)
def test_aqi_monotonic_property(low: float, extra: float) -> None:
    """Why: a higher concentration must never produce a lower index."""
    first = compute_aqi(pm2_5=low, pm10=None, no2=None, o3=None, scale="naqi_in")
    second = compute_aqi(pm2_5=low + extra, pm10=None, no2=None, o3=None, scale="naqi_in")
    assert first.value is not None and second.value is not None
    assert second.value >= first.value
    assert second.value >= 0


@given(
    c_out=st.floats(min_value=10, max_value=500, allow_nan=False, allow_infinity=False),
    area=st.floats(min_value=8, max_value=60, allow_nan=False, allow_infinity=False),
    cadr_low=st.floats(min_value=0, max_value=300, allow_nan=False, allow_infinity=False),
    extra=st.floats(min_value=1, max_value=500, allow_nan=False, allow_infinity=False),
)
@settings(max_examples=25)
def test_indoor_reduction_increases_with_cadr_property(
    c_out: float, area: float, cadr_low: float, extra: float
) -> None:
    """Why: more clean-air delivery must not raise indoor PM2.5."""
    low = indoor_pm25(c_out=c_out, room_area_m2=area, leakiness="average", cadr_m3h=cadr_low)
    high = indoor_pm25(c_out=c_out, room_area_m2=area, leakiness="average", cadr_m3h=cadr_low + extra)
    assert high.estimate <= low.estimate + 1e-6


def test_indoor_range_contains_estimate() -> None:
    """Why: the published uncertainty band has to contain the point estimate."""
    result = indoor_pm25(c_out=180, room_area_m2=14, leakiness="average", cadr_m3h=200)
    assert result.low <= result.estimate <= result.high


@given(wind=st.floats(min_value=0, max_value=40, allow_nan=False, allow_infinity=False))
@settings(max_examples=20)
def test_stagnation_wind_property(wind: float) -> None:
    slower = smog_trap_hour(wind_kmh=wind, temp_c=4, humidity=90, boundary_layer_m=120)
    faster = smog_trap_hour(wind_kmh=wind + 5, temp_c=4, humidity=90, boundary_layer_m=120)
    assert slower is not None and faster is not None
    assert faster <= slower + 1e-9


@given(data=st.lists(st.floats(min_value=1, max_value=300, allow_nan=False, allow_infinity=False), min_size=8, max_size=20))
@settings(max_examples=20)
def test_best_window_is_global_minimum_property(data: list[float]) -> None:
    """Why: the advertised best hour has to actually be the lowest eligible mean."""
    hours = [index % 24 for index in range(len(data))]
    labels = [f"{index:02d}:00" for index in range(len(data) + 1)]
    best, _ = best_and_worst(data, hours, labels, length=1, allowed=set(range(6, 21)))
    if best is None:
        return
    means = []
    for index, hour in enumerate(hours):
        if hour in set(range(6, 21)):
            means.append(data[index])
    assert best.mean_pm25 <= min(means) + 1e-6


@given(st.lists(st.integers(min_value=0, max_value=5), min_size=3, max_size=6))
@settings(max_examples=15)
def test_ranking_order_independent(order: list[int]) -> None:
    """Why: the same actions must rank the same way no matter the catalogue order."""
    items = [
        RankInput(id=f"a{index}", category="indoor" if index % 2 == 0 else "routine", impact_norm=index / 10, effort=1, cost_band="free")
        for index in range(len(order))
    ]
    flipped = list(reversed(items))
    kwargs = {"effort_weight": {"1": 1.0}, "cost_penalty": {"free": 1.0}, "max_per_category": 2, "limit": 8}
    assert rank_actions(items, **kwargs) == rank_actions(flipped, **kwargs)


@given(
    conc=st.floats(min_value=0, max_value=300, allow_nan=False, allow_infinity=False),
    hours=st.floats(min_value=0.1, max_value=3, allow_nan=False, allow_infinity=False),
)
@settings(max_examples=15)
def test_dose_monotone_in_concentration(conc: float, hours: float) -> None:
    low = inhaled_dose(concentration_ug_m3=conc, group="adult", activity="rest", hours=hours)
    high = inhaled_dose(concentration_ug_m3=conc + 10, group="adult", activity="rest", hours=hours)
    assert high >= low
    assert low >= 0


@given(cadr=st.floats(min_value=0, max_value=800, allow_nan=False, allow_infinity=False))
@settings(max_examples=15)
def test_zero_cadr_does_not_exceed_outdoor(cadr: float) -> None:
    sealed = indoor_pm25(c_out=100, room_area_m2=12, leakiness="average", cadr_m3h=0)
    assert sealed.baseline <= 100 + 1e-6
    running = indoor_pm25(c_out=100, room_area_m2=12, leakiness="average", cadr_m3h=cadr)
    assert running.low <= running.estimate <= running.high
