"""Hand-calculated WACC fixtures.

rf=3%, β=1.2, ERP=5% → ke = 3% + 1.2×5% = 9%
kd pre-tax 6%, tax 25% → kd after tax = 4.5%
E/D = 70/30 → WACC = 0.7×9% + 0.3×4.5% = 7.65%
"""

import pytest

from valuation_toolkit import wacc
from valuation_toolkit.inputs import WACCInputs

INPUTS = WACCInputs(
    risk_free_rate=0.03,
    equity_risk_premium=0.05,
    beta=1.2,
    pretax_cost_of_debt=0.06,
    target_debt_weight=0.30,
)


def test_cost_of_equity_capm():
    assert wacc.cost_of_equity(INPUTS) == pytest.approx(0.09)


def test_cost_of_equity_with_size_premium():
    small = WACCInputs(**{**INPUTS.__dict__, "size_premium": 0.02})
    assert wacc.cost_of_equity(small) == pytest.approx(0.11)


def test_after_tax_cost_of_debt():
    assert wacc.after_tax_cost_of_debt(INPUTS, tax_rate=0.25) == pytest.approx(0.045)


def test_wacc_weighted_average():
    result = wacc.build(INPUTS, tax_rate=0.25)
    assert result.equity_weight == pytest.approx(0.70)
    assert result.wacc == pytest.approx(0.0765)


def test_all_equity_firm_wacc_equals_ke():
    unlevered = WACCInputs(**{**INPUTS.__dict__, "target_debt_weight": 0.0})
    result = wacc.build(unlevered, tax_rate=0.25)
    assert result.wacc == pytest.approx(result.cost_of_equity)
