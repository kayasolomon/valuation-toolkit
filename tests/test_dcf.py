"""DCF forecast, terminal value, and EV→equity→per-share bridge against the
hand-calculated toy fixture (see conftest.toy docstring for the arithmetic)."""

import pytest

from valuation_toolkit import dcf


def test_forecast_line_items(toy):
    lines = dcf.forecast_fcff(toy.dcf)
    assert lines["revenue"][0] == pytest.approx(110.0)
    assert lines["ebitda"][0] == pytest.approx(22.0)
    assert lines["da"][0] == pytest.approx(5.5)
    assert lines["ebit"][0] == pytest.approx(16.5)
    assert lines["nopat"][0] == pytest.approx(13.2)
    assert lines["capex"][0] == pytest.approx(6.6)
    assert lines["delta_nwc"][0] == pytest.approx(1.0)
    assert lines["fcff"][0] == pytest.approx(11.1)


def test_terminal_value_gordon():
    # TV = 100 × 1.02 / (0.08 − 0.02) = 1700
    assert dcf.terminal_value_gordon(100.0, wacc=0.08, terminal_growth=0.02) == pytest.approx(1700.0)


def test_terminal_value_requires_wacc_above_growth():
    with pytest.raises(ValueError):
        dcf.terminal_value_gordon(100.0, wacc=0.02, terminal_growth=0.03)


def test_full_bridge_hand_calculated(toy):
    result = dcf.run(toy, wacc=0.10)
    assert result.pv_fcff[0] == pytest.approx(11.1 / 1.1)
    assert result.tv_gordon == pytest.approx(141.525)
    assert result.pv_tv_gordon == pytest.approx(141.525 / 1.1)
    assert result.enterprise_value == pytest.approx(138.75)
    assert result.equity_value == pytest.approx(118.75)
    assert result.value_per_share == pytest.approx(11.875)


def test_exit_multiple_cross_check(toy):
    result = dcf.run(toy, wacc=0.10)
    # EBITDA_n = 22, exit multiple 6.0 → TV = 132, PV = 120
    assert result.tv_exit == pytest.approx(132.0)
    assert result.pv_tv_exit == pytest.approx(120.0)
    assert result.implied_exit_multiple == pytest.approx(141.525 / 22.0)


def test_scenarios_shift_value_in_right_direction(toy):
    base = dcf.run(toy, wacc=0.10)
    bull = dcf.run(toy, wacc=0.10, scenario="bull")
    bear = dcf.run(toy, wacc=0.10, scenario="bear")
    assert bear.value_per_share < base.value_per_share < bull.value_per_share


def test_unknown_scenario_raises(toy):
    with pytest.raises(KeyError):
        dcf.run(toy, wacc=0.10, scenario="chaos")


def test_multi_year_discounting(meridian):
    """PV factors compound: PV_t = FCFF_t / (1+w)^t for every year t."""
    result = dcf.run(meridian, wacc=0.09)
    for t, (cf, pv) in enumerate(zip(result.fcff, result.pv_fcff), start=1):
        assert pv == pytest.approx(cf / 1.09**t)


def test_meridian_example_is_sane(meridian):
    result = dcf.run(meridian, wacc=0.0871)
    assert 0.0 < result.value_per_share < 10.0        # per-share in plausible range
    assert 0.5 < result.pv_terminal_share < 0.9       # TV dominates but not absurdly
