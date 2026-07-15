"""WACC build-up via CAPM.

Formulas:
    cost of equity (CAPM):  ke = rf + β × ERP + size premium
    after-tax cost of debt: kd = pre-tax kd × (1 − tax rate)
    WACC:                   wacc = (1 − wd) × ke + wd × kd
where wd = D / (D + E) is the target debt weight.
"""

from __future__ import annotations

from dataclasses import dataclass

from .inputs import WACCInputs


@dataclass
class WACCResult:
    cost_of_equity: float
    after_tax_cost_of_debt: float
    equity_weight: float
    debt_weight: float
    wacc: float


def cost_of_equity(inputs: WACCInputs) -> float:
    """ke = rf + β × ERP + size premium."""
    return (
        inputs.risk_free_rate
        + inputs.beta * inputs.equity_risk_premium
        + inputs.size_premium
    )


def after_tax_cost_of_debt(inputs: WACCInputs, tax_rate: float) -> float:
    """kd = pre-tax kd × (1 − t)."""
    return inputs.pretax_cost_of_debt * (1.0 - tax_rate)


def build(inputs: WACCInputs, tax_rate: float) -> WACCResult:
    """Weighted average: wacc = we × ke + wd × kd(after tax)."""
    ke = cost_of_equity(inputs)
    kd = after_tax_cost_of_debt(inputs, tax_rate)
    wd = inputs.target_debt_weight
    we = 1.0 - wd
    return WACCResult(
        cost_of_equity=ke,
        after_tax_cost_of_debt=kd,
        equity_weight=we,
        debt_weight=wd,
        wacc=we * ke + wd * kd,
    )
