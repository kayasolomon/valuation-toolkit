from pathlib import Path

import pytest

from valuation_toolkit import inputs
from valuation_toolkit.inputs import (
    Assumptions,
    CompanyInputs,
    CompsInputs,
    DCFInputs,
    Peer,
    ScenarioDelta,
    WACCInputs,
)

EXAMPLE = Path(__file__).parent.parent / "examples" / "meridian_retail.yaml"


@pytest.fixture(scope="session")
def meridian() -> Assumptions:
    return inputs.load(EXAMPLE)


@pytest.fixture
def toy() -> Assumptions:
    """Tiny 1-year case whose every number is hand-checkable.

    Y1: revenue 110, EBITDA 22, D&A 5.5, EBIT 16.5, NOPAT 13.2,
    capex 6.6, ΔNWC 1.0 → FCFF 11.1.
    At WACC 10%: PV(FCFF) = 10.0909…;
    TV(Gordon, g=2%) = 11.1 × 1.02 / 0.08 = 141.525, PV = 128.6590…;
    EV = 138.75; equity = 118.75; per share (10 shares) = 11.875.
    """
    return Assumptions(
        company=CompanyInputs(
            name="Toyco", currency="USD", shares_outstanding_m=10.0, net_debt_m=20.0
        ),
        dcf=DCFInputs(
            revenue_m=100.0,
            revenue_growth=[0.10],
            ebitda_margin=0.20,
            da_pct_revenue=0.05,
            capex_pct_revenue=0.06,
            nwc_pct_revenue=0.10,
            tax_rate=0.20,
            terminal_growth=0.02,
            exit_ev_ebitda=6.0,
        ),
        wacc=WACCInputs(
            risk_free_rate=0.03,
            equity_risk_premium=0.05,
            beta=1.2,
            pretax_cost_of_debt=0.06,
            target_debt_weight=0.30,
        ),
        comps=CompsInputs(
            target_ebitda_m=20.0,
            target_sales_m=100.0,
            target_net_income_m=10.0,
            peers=[
                Peer(name="P1", ev_m=80.0, ebitda_m=10.0, sales_m=100.0, price=8.0, eps=1.0),
                Peer(name="P2", ev_m=100.0, ebitda_m=10.0, sales_m=100.0, price=10.0, eps=1.0),
                Peer(name="P3", ev_m=120.0, ebitda_m=10.0, sales_m=100.0, price=12.0, eps=1.0),
                Peer(name="P4", ev_m=140.0, ebitda_m=10.0, sales_m=100.0, price=14.0, eps=1.0),
            ],
        ),
        scenarios={
            "bull": ScenarioDelta(revenue_growth_delta=0.05, ebitda_margin_delta=0.02),
            "bear": ScenarioDelta(revenue_growth_delta=-0.05, ebitda_margin_delta=-0.02),
        },
    )
