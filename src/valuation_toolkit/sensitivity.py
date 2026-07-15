"""Two-way sensitivity: value per share across WACC × terminal growth."""

from __future__ import annotations

from dataclasses import dataclass, replace

from . import dcf
from .inputs import Assumptions


@dataclass
class SensitivityTable:
    wacc_values: list[float]        # rows
    growth_values: list[float]      # columns
    per_share: list[list[float]]    # per_share[i][j] at (wacc_i, growth_j)


def build(
    assumptions: Assumptions,
    base_wacc: float,
    wacc_step: float = 0.005,
    growth_step: float = 0.005,
    steps: int = 2,
) -> SensitivityTable:
    """Grid of value-per-share for WACC and terminal growth ± `steps` × step.

    Cells where WACC ≤ terminal growth (Gordon undefined) are returned as
    float('nan') rather than raising, so extreme corners don't kill the table.
    """
    base_growth = assumptions.dcf.terminal_growth
    wacc_values = [base_wacc + wacc_step * i for i in range(-steps, steps + 1)]
    growth_values = [base_growth + growth_step * j for j in range(-steps, steps + 1)]

    table: list[list[float]] = []
    for w in wacc_values:
        row: list[float] = []
        for g in growth_values:
            adjusted = replace(
                assumptions, dcf=replace(assumptions.dcf, terminal_growth=g)
            )
            try:
                row.append(dcf.run(adjusted, wacc=w).value_per_share)
            except ValueError:
                row.append(float("nan"))
        table.append(row)
    return SensitivityTable(wacc_values, growth_values, table)
