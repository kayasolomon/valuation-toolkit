"""Assumption-file loading and validation (YAML or JSON)."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

import yaml


@dataclass
class CompanyInputs:
    name: str
    currency: str
    shares_outstanding_m: float
    net_debt_m: float
    ticker: str = ""


@dataclass
class DCFInputs:
    revenue_m: float                 # last actual full-year revenue
    revenue_growth: list[float]      # one growth rate per forecast year
    ebitda_margin: float
    da_pct_revenue: float
    capex_pct_revenue: float
    nwc_pct_revenue: float           # ΔNWC = nwc_pct_revenue × Δrevenue
    tax_rate: float
    terminal_growth: float
    exit_ev_ebitda: float

    @property
    def years(self) -> int:
        return len(self.revenue_growth)


@dataclass
class WACCInputs:
    risk_free_rate: float
    equity_risk_premium: float
    beta: float
    pretax_cost_of_debt: float
    target_debt_weight: float        # D / (D + E)
    size_premium: float = 0.0


@dataclass
class ScenarioDelta:
    revenue_growth_delta: float = 0.0
    ebitda_margin_delta: float = 0.0


@dataclass
class Peer:
    name: str
    ev_m: float
    ebitda_m: float
    sales_m: float
    price: float
    eps: float


@dataclass
class CompsInputs:
    target_ebitda_m: float
    target_sales_m: float
    target_net_income_m: float
    peers: list[Peer]


@dataclass
class Assumptions:
    company: CompanyInputs
    dcf: DCFInputs
    wacc: WACCInputs
    comps: CompsInputs
    scenarios: dict[str, ScenarioDelta] = field(default_factory=dict)


def _validate(a: Assumptions) -> None:
    if a.company.shares_outstanding_m <= 0:
        raise ValueError("shares_outstanding_m must be positive")
    if not a.dcf.revenue_growth:
        raise ValueError("revenue_growth must list at least one forecast year")
    if not 0 <= a.dcf.tax_rate < 1:
        raise ValueError("tax_rate must be in [0, 1)")
    if not 0 <= a.wacc.target_debt_weight < 1:
        raise ValueError("target_debt_weight must be in [0, 1)")


def load(path: str | Path) -> Assumptions:
    """Load an assumptions file (.yaml/.yml/.json) into typed inputs."""
    path = Path(path)
    text = path.read_text(encoding="utf-8")
    raw = json.loads(text) if path.suffix == ".json" else yaml.safe_load(text)

    comps_raw = raw["comps"]
    target = comps_raw["target_metrics"]
    assumptions = Assumptions(
        company=CompanyInputs(**raw["company"]),
        dcf=DCFInputs(**raw["dcf"]),
        wacc=WACCInputs(**raw["wacc"]),
        comps=CompsInputs(
            target_ebitda_m=target["ebitda_m"],
            target_sales_m=target["sales_m"],
            target_net_income_m=target["net_income_m"],
            peers=[Peer(**p) for p in comps_raw["peers"]],
        ),
        scenarios={
            name: ScenarioDelta(**delta)
            for name, delta in raw.get("scenarios", {}).items()
        },
    )
    _validate(assumptions)
    return assumptions
