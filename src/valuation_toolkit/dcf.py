"""Driver-based FCFF DCF model.

Forecast build (per year t):
    revenue_t = revenue_{t-1} × (1 + g_t)
    EBITDA_t  = revenue_t × EBITDA margin
    D&A_t     = revenue_t × D&A %            EBIT_t = EBITDA_t − D&A_t
    NOPAT_t   = EBIT_t × (1 − tax rate)
    capex_t   = revenue_t × capex %
    ΔNWC_t    = (revenue_t − revenue_{t-1}) × NWC % of revenue
    FCFF_t    = NOPAT_t + D&A_t − capex_t − ΔNWC_t

Discounting uses year-end convention: PV_t = FCFF_t / (1 + WACC)^t.

Terminal value (both computed; Gordon drives the headline number, the exit
multiple is a cross-check):
    Gordon:        TV = FCFF_n × (1 + g∞) / (WACC − g∞)
    Exit multiple: TV = EBITDA_n × exit EV/EBITDA

Bridge: EV = Σ PV(FCFF) + PV(TV);  equity = EV − net debt;
        value per share = equity / shares outstanding.
"""

from __future__ import annotations

from dataclasses import dataclass, replace

from .inputs import Assumptions, DCFInputs, ScenarioDelta


@dataclass
class DCFResult:
    scenario: str
    wacc: float
    revenue: list[float]
    ebitda: list[float]
    ebit: list[float]
    nopat: list[float]
    da: list[float]
    capex: list[float]
    delta_nwc: list[float]
    fcff: list[float]
    pv_fcff: list[float]
    tv_gordon: float
    pv_tv_gordon: float
    tv_exit: float
    pv_tv_exit: float
    enterprise_value: float
    equity_value: float
    value_per_share: float
    implied_exit_multiple: float   # what Gordon TV implies as EV/EBITDA_n

    @property
    def pv_terminal_share(self) -> float:
        """Fraction of EV sitting in the terminal value — a sanity metric."""
        return self.pv_tv_gordon / self.enterprise_value if self.enterprise_value else 0.0


def apply_scenario(dcf_inputs: DCFInputs, delta: ScenarioDelta) -> DCFInputs:
    """Shift growth and margin by the scenario deltas, leaving the rest unchanged."""
    return replace(
        dcf_inputs,
        revenue_growth=[g + delta.revenue_growth_delta for g in dcf_inputs.revenue_growth],
        ebitda_margin=dcf_inputs.ebitda_margin + delta.ebitda_margin_delta,
    )


def forecast_fcff(inputs: DCFInputs) -> dict[str, list[float]]:
    """Build the driver-based forecast; returns per-line-item lists."""
    revenue, ebitda, ebit, nopat, da, capex, delta_nwc, fcff = ([] for _ in range(8))
    prev_revenue = inputs.revenue_m
    for growth in inputs.revenue_growth:
        rev = prev_revenue * (1.0 + growth)
        e_bitda = rev * inputs.ebitda_margin
        d_a = rev * inputs.da_pct_revenue
        e_bit = e_bitda - d_a
        n_opat = e_bit * (1.0 - inputs.tax_rate)
        c_apex = rev * inputs.capex_pct_revenue
        d_nwc = (rev - prev_revenue) * inputs.nwc_pct_revenue
        revenue.append(rev)
        ebitda.append(e_bitda)
        ebit.append(e_bit)
        nopat.append(n_opat)
        da.append(d_a)
        capex.append(c_apex)
        delta_nwc.append(d_nwc)
        fcff.append(n_opat + d_a - c_apex - d_nwc)
        prev_revenue = rev
    return {
        "revenue": revenue, "ebitda": ebitda, "ebit": ebit, "nopat": nopat,
        "da": da, "capex": capex, "delta_nwc": delta_nwc, "fcff": fcff,
    }


def terminal_value_gordon(final_fcff: float, wacc: float, terminal_growth: float) -> float:
    """TV = FCFF_n × (1 + g∞) / (WACC − g∞). Requires WACC > g∞."""
    if wacc <= terminal_growth:
        raise ValueError(
            f"WACC ({wacc:.2%}) must exceed terminal growth ({terminal_growth:.2%})"
        )
    return final_fcff * (1.0 + terminal_growth) / (wacc - terminal_growth)


def run(assumptions: Assumptions, wacc: float, scenario: str = "base") -> DCFResult:
    """Run the full DCF for one scenario at the given discount rate."""
    dcf_inputs = assumptions.dcf
    if scenario != "base":
        if scenario not in assumptions.scenarios:
            raise KeyError(f"scenario {scenario!r} not defined in assumptions")
        dcf_inputs = apply_scenario(dcf_inputs, assumptions.scenarios[scenario])

    lines = forecast_fcff(dcf_inputs)
    fcff = lines["fcff"]
    n = len(fcff)
    discount = [(1.0 + wacc) ** t for t in range(1, n + 1)]
    pv_fcff = [cf / d for cf, d in zip(fcff, discount)]

    tv_gordon = terminal_value_gordon(fcff[-1], wacc, dcf_inputs.terminal_growth)
    tv_exit = lines["ebitda"][-1] * dcf_inputs.exit_ev_ebitda
    pv_tv_gordon = tv_gordon / discount[-1]
    pv_tv_exit = tv_exit / discount[-1]

    enterprise_value = sum(pv_fcff) + pv_tv_gordon
    equity_value = enterprise_value - assumptions.company.net_debt_m
    value_per_share = equity_value / assumptions.company.shares_outstanding_m

    return DCFResult(
        scenario=scenario,
        wacc=wacc,
        revenue=lines["revenue"],
        ebitda=lines["ebitda"],
        ebit=lines["ebit"],
        nopat=lines["nopat"],
        da=lines["da"],
        capex=lines["capex"],
        delta_nwc=lines["delta_nwc"],
        fcff=fcff,
        pv_fcff=pv_fcff,
        tv_gordon=tv_gordon,
        pv_tv_gordon=pv_tv_gordon,
        tv_exit=tv_exit,
        pv_tv_exit=pv_tv_exit,
        enterprise_value=enterprise_value,
        equity_value=equity_value,
        value_per_share=value_per_share,
        implied_exit_multiple=tv_gordon / lines["ebitda"][-1],
    )
