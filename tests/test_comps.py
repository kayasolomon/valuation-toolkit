"""Comps statistics and implied ranges against hand-checked fixtures.

Toy peer set gives EV/EBITDA multiples [8, 10, 12, 14]:
    Q1 = 9.5, median = 11, Q3 = 12.5 (linear interpolation)
Target EBITDA 20, net debt 20, shares 10:
    implied per share at median = (11 × 20 − 20) / 10 = 20.0
P/E multiples are also [8, 10, 12, 14]; net income 10:
    implied per share at median = 11 × 10 / 10 = 11.0
"""

import pytest

from valuation_toolkit import comps


def test_peer_multiples(toy):
    multiples = comps.peer_multiples(toy.comps.peers)
    assert multiples["EV/EBITDA"] == pytest.approx([8.0, 10.0, 12.0, 14.0])
    assert multiples["EV/Sales"] == pytest.approx([0.8, 1.0, 1.2, 1.4])
    assert multiples["P/E"] == pytest.approx([8.0, 10.0, 12.0, 14.0])


def test_quartile_stats():
    stats = comps.summarise("EV/EBITDA", [8.0, 10.0, 12.0, 14.0])
    assert stats.q1 == pytest.approx(9.5)
    assert stats.median == pytest.approx(11.0)
    assert stats.q3 == pytest.approx(12.5)


def test_implied_range_ev_multiple(toy):
    result = comps.run(toy)
    ev_ebitda = next(r for r in result.implied if r.multiple == "EV/EBITDA")
    assert ev_ebitda.low == pytest.approx((9.5 * 20 - 20) / 10)    # 17.0
    assert ev_ebitda.mid == pytest.approx(20.0)
    assert ev_ebitda.high == pytest.approx((12.5 * 20 - 20) / 10)  # 23.0


def test_implied_range_pe_skips_net_debt(toy):
    result = comps.run(toy)
    pe = next(r for r in result.implied if r.multiple == "P/E")
    assert pe.mid == pytest.approx(11.0)
    assert pe.low < pe.mid < pe.high


def test_meridian_ranges_ordered(meridian):
    result = comps.run(meridian)
    assert len(result.implied) == 3
    for implied in result.implied:
        assert implied.low <= implied.mid <= implied.high
