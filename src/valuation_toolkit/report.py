"""Terminal report: WACC build-up, DCF summary, sensitivity, football field."""

from __future__ import annotations

import math

from .comps import CompsResult
from .dcf import DCFResult
from .inputs import Assumptions
from .sensitivity import SensitivityTable
from .wacc import WACCResult

RULE = "─" * 74
BAR_WIDTH = 34


def _fmt_money(value: float, currency: str) -> str:
    return f"{currency} {value:,.2f}"


def render_wacc(w: WACCResult) -> str:
    return (
        f"WACC build-up\n"
        f"  Cost of equity (CAPM)      {w.cost_of_equity:7.2%}\n"
        f"  Cost of debt (after tax)   {w.after_tax_cost_of_debt:7.2%}\n"
        f"  Weights (E / D)            {w.equity_weight:.0%} / {w.debt_weight:.0%}\n"
        f"  WACC                       {w.wacc:7.2%}"
    )


def render_dcf(results: dict[str, DCFResult], assumptions: Assumptions) -> str:
    currency = assumptions.company.currency
    base = results["base"]
    lines = [
        "DCF (FCFF) — per-share values by scenario",
    ]
    for name, result in results.items():
        lines.append(f"  {name:<6} {_fmt_money(result.value_per_share, currency):>14}")
    lines += [
        "",
        f"  Base EV {base.enterprise_value:,.0f}m − net debt "
        f"{assumptions.company.net_debt_m:,.0f}m = equity {base.equity_value:,.0f}m",
        f"  Terminal value is {base.pv_terminal_share:.0%} of EV "
        f"(Gordon at g={assumptions.dcf.terminal_growth:.1%}; "
        f"implied exit EV/EBITDA {base.implied_exit_multiple:.1f}x "
        f"vs {assumptions.dcf.exit_ev_ebitda:.1f}x assumption)",
    ]
    return "\n".join(lines)


def render_sensitivity(table: SensitivityTable, currency: str) -> str:
    header = "  WACC \\ g∞ " + "".join(f"{g:>9.2%}" for g in table.growth_values)
    rows = [header]
    for wacc, row in zip(table.wacc_values, table.per_share):
        cells = "".join(
            f"{'   n/a':>9}" if math.isnan(v) else f"{v:>9.2f}" for v in row
        )
        rows.append(f"  {wacc:>8.2%} {cells}")
    return f"Sensitivity — value per share ({currency}), WACC × terminal growth\n" + "\n".join(rows)


def render_football_field(
    dcf_results: dict[str, DCFResult], comps_result: CompsResult, currency: str
) -> str:
    """Text football field: one [low ── high] bar per method on a shared scale."""
    dcf_values = [r.value_per_share for r in dcf_results.values()]
    entries: list[tuple[str, float, float, float]] = [
        ("DCF (bear/base/bull)", min(dcf_values), dcf_results["base"].value_per_share,
         max(dcf_values)),
    ]
    for implied in comps_result.implied:
        entries.append((f"Comps {implied.multiple} (IQR)", implied.low, implied.mid, implied.high))

    lo = min(e[1] for e in entries)
    hi = max(e[3] for e in entries)
    span = (hi - lo) or 1.0

    def col(value: float) -> int:
        return round((value - lo) / span * (BAR_WIDTH - 1))

    lines = [f"Football field — implied value per share ({currency})"]
    for name, low, mid, high in entries:
        bar = [" "] * BAR_WIDTH
        for i in range(col(low), col(high) + 1):
            bar[i] = "─"
        bar[col(low)] = "├"
        bar[col(high)] = "┤"
        bar[col(mid)] = "●"
        lines.append(f"  {name:<24} {low:>7.2f} {''.join(bar)} {high:>7.2f}")
    lines.append(f"  {'':24} (● = midpoint; scale {lo:.2f}–{hi:.2f})")
    return "\n".join(lines)


def render(
    assumptions: Assumptions,
    wacc_result: WACCResult,
    dcf_results: dict[str, DCFResult],
    sens: SensitivityTable,
    comps_result: CompsResult,
) -> str:
    company = assumptions.company
    currency = company.currency
    sections = [
        RULE,
        f"Valuation summary — {company.name}"
        + (f" ({company.ticker})" if company.ticker else ""),
        RULE,
        render_wacc(wacc_result),
        "",
        render_dcf(dcf_results, assumptions),
        "",
        render_sensitivity(sens, currency),
        "",
        render_football_field(dcf_results, comps_result, currency),
        RULE,
        "Educational/illustrative output — not investment advice. See README.",
    ]
    return "\n".join(sections)
