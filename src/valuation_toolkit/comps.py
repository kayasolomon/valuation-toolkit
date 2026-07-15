"""Trading comparables: peer multiples → implied valuation ranges.

Multiples computed per peer:
    EV/EBITDA = enterprise value / EBITDA
    EV/Sales  = enterprise value / sales
    P/E       = share price / EPS

For each multiple the peer set is summarised by quartiles (25th percentile,
median, 75th percentile — linear interpolation). Implied values for the
target:
    EV multiples: implied EV = multiple × target metric,
                  implied equity = EV − net debt
    P/E:          implied equity = multiple × target net income
    per share   = implied equity / shares outstanding
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .inputs import Assumptions, Peer


@dataclass
class MultipleStats:
    name: str
    values: list[float]          # one per peer
    q1: float
    median: float
    q3: float


@dataclass
class ImpliedRange:
    multiple: str
    low: float                   # per-share value at Q1 multiple
    mid: float                   # at median
    high: float                  # at Q3


@dataclass
class CompsResult:
    stats: list[MultipleStats]
    implied: list[ImpliedRange]


def peer_multiples(peers: list[Peer]) -> dict[str, list[float]]:
    return {
        "EV/EBITDA": [p.ev_m / p.ebitda_m for p in peers],
        "EV/Sales": [p.ev_m / p.sales_m for p in peers],
        "P/E": [p.price / p.eps for p in peers],
    }


def summarise(name: str, values: list[float]) -> MultipleStats:
    arr = np.asarray(values, dtype=float)
    q1, median, q3 = np.percentile(arr, [25, 50, 75])
    return MultipleStats(name=name, values=values, q1=float(q1), median=float(median), q3=float(q3))


def run(assumptions: Assumptions) -> CompsResult:
    comps = assumptions.comps
    company = assumptions.company
    shares = company.shares_outstanding_m
    net_debt = company.net_debt_m

    stats = [summarise(name, vals) for name, vals in peer_multiples(comps.peers).items()]

    def ev_to_per_share(multiple: float, metric: float) -> float:
        return (multiple * metric - net_debt) / shares

    implied = []
    for stat in stats:
        if stat.name == "EV/EBITDA":
            metric, to_ps = comps.target_ebitda_m, ev_to_per_share
        elif stat.name == "EV/Sales":
            metric, to_ps = comps.target_sales_m, ev_to_per_share
        else:  # P/E applies straight to equity
            metric = comps.target_net_income_m
            def to_ps(multiple, metric):  # noqa: E306
                return multiple * metric / shares
        implied.append(
            ImpliedRange(
                multiple=stat.name,
                low=to_ps(stat.q1, metric),
                mid=to_ps(stat.median, metric),
                high=to_ps(stat.q3, metric),
            )
        )
    return CompsResult(stats=stats, implied=implied)
