"""Excel workbook output via openpyxl: Assumptions, DCF, Sensitivity, Comps."""

from __future__ import annotations

import math
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill

from .comps import CompsResult
from .dcf import DCFResult
from .inputs import Assumptions
from .sensitivity import SensitivityTable
from .wacc import WACCResult

HEADER_FONT = Font(bold=True, color="FFFFFF")
HEADER_FILL = PatternFill("solid", fgColor="1F3864")
BOLD = Font(bold=True)
NUM = "#,##0.0"
PCT = "0.00%"
PER_SHARE = "#,##0.00"


def _header_row(sheet, row: int, labels: list[str]) -> None:
    for col, label in enumerate(labels, start=1):
        cell = sheet.cell(row=row, column=col, value=label)
        cell.font = HEADER_FONT
        cell.fill = HEADER_FILL
        cell.alignment = Alignment(horizontal="center")


def _assumptions_sheet(wb: Workbook, a: Assumptions, wacc_result: WACCResult) -> None:
    ws = wb.active
    ws.title = "Assumptions"
    ws.column_dimensions["A"].width = 34
    ws.column_dimensions["B"].width = 16
    rows: list[tuple[str, object, str | None]] = [
        ("Company", a.company.name, None),
        ("Currency", a.company.currency, None),
        ("Shares outstanding (m)", a.company.shares_outstanding_m, NUM),
        ("Net debt (m)", a.company.net_debt_m, NUM),
        ("", "", None),
        ("Last actual revenue (m)", a.dcf.revenue_m, NUM),
        ("EBITDA margin", a.dcf.ebitda_margin, PCT),
        ("D&A % revenue", a.dcf.da_pct_revenue, PCT),
        ("Capex % revenue", a.dcf.capex_pct_revenue, PCT),
        ("NWC % revenue", a.dcf.nwc_pct_revenue, PCT),
        ("Tax rate", a.dcf.tax_rate, PCT),
        ("Terminal growth", a.dcf.terminal_growth, PCT),
        ("Exit EV/EBITDA", a.dcf.exit_ev_ebitda, NUM),
        ("", "", None),
        ("Risk-free rate", a.wacc.risk_free_rate, PCT),
        ("Equity risk premium", a.wacc.equity_risk_premium, PCT),
        ("Beta", a.wacc.beta, NUM),
        ("Size premium", a.wacc.size_premium, PCT),
        ("Pre-tax cost of debt", a.wacc.pretax_cost_of_debt, PCT),
        ("Target debt weight", a.wacc.target_debt_weight, PCT),
        ("WACC", wacc_result.wacc, PCT),
    ]
    for i, (label, value, fmt) in enumerate(rows, start=1):
        ws.cell(row=i, column=1, value=label).font = BOLD
        cell = ws.cell(row=i, column=2, value=value)
        if fmt:
            cell.number_format = fmt
    for growth_col, g in enumerate(a.dcf.revenue_growth, start=1):
        ws.cell(row=len(rows) + 2, column=1, value="Revenue growth by year").font = BOLD
        cell = ws.cell(row=len(rows) + 2, column=1 + growth_col, value=g)
        cell.number_format = PCT


def _dcf_sheet(wb: Workbook, result: DCFResult, a: Assumptions) -> None:
    ws = wb.create_sheet("DCF Model")
    ws.column_dimensions["A"].width = 24
    years = [f"Y{i}" for i in range(1, len(result.revenue) + 1)]
    _header_row(ws, 1, ["Line item (m)"] + years)
    lines = [
        ("Revenue", result.revenue),
        ("EBITDA", result.ebitda),
        ("D&A", result.da),
        ("EBIT", result.ebit),
        ("NOPAT", result.nopat),
        ("Capex", result.capex),
        ("Δ NWC", result.delta_nwc),
        ("FCFF", result.fcff),
        ("PV of FCFF", result.pv_fcff),
    ]
    for row, (label, values) in enumerate(lines, start=2):
        ws.cell(row=row, column=1, value=label).font = BOLD
        for col, value in enumerate(values, start=2):
            cell = ws.cell(row=row, column=col, value=value)
            cell.number_format = NUM

    bridge_start = len(lines) + 3
    bridge = [
        ("Terminal value (Gordon)", result.tv_gordon, NUM),
        ("PV of terminal value", result.pv_tv_gordon, NUM),
        ("TV cross-check (exit multiple)", result.tv_exit, NUM),
        ("Enterprise value", result.enterprise_value, NUM),
        ("Less: net debt", -a.company.net_debt_m, NUM),
        ("Equity value", result.equity_value, NUM),
        ("Value per share", result.value_per_share, PER_SHARE),
    ]
    for i, (label, value, fmt) in enumerate(bridge):
        row = bridge_start + i
        ws.cell(row=row, column=1, value=label).font = BOLD
        cell = ws.cell(row=row, column=2, value=value)
        cell.number_format = fmt


def _sensitivity_sheet(wb: Workbook, table: SensitivityTable) -> None:
    ws = wb.create_sheet("Sensitivity")
    ws.column_dimensions["A"].width = 12
    _header_row(ws, 1, ["WACC \\ g"] + [f"{g:.2%}" for g in table.growth_values])
    for i, (wacc, row_vals) in enumerate(zip(table.wacc_values, table.per_share), start=2):
        ws.cell(row=i, column=1, value=f"{wacc:.2%}").font = BOLD
        for j, value in enumerate(row_vals, start=2):
            cell = ws.cell(row=i, column=j, value=None if math.isnan(value) else value)
            cell.number_format = PER_SHARE


def _comps_sheet(wb: Workbook, comps_result: CompsResult, a: Assumptions) -> None:
    ws = wb.create_sheet("Comps")
    ws.column_dimensions["A"].width = 24
    _header_row(ws, 1, ["Peer", "EV/EBITDA", "EV/Sales", "P/E"])
    by_name = {s.name: s for s in comps_result.stats}
    for i, peer in enumerate(a.comps.peers):
        ws.cell(row=2 + i, column=1, value=peer.name)
        for col, mult in enumerate(["EV/EBITDA", "EV/Sales", "P/E"], start=2):
            cell = ws.cell(row=2 + i, column=col, value=by_name[mult].values[i])
            cell.number_format = NUM
    stats_start = len(a.comps.peers) + 3
    for offset, (label, attr) in enumerate(
        [("Q1", "q1"), ("Median", "median"), ("Q3", "q3")]
    ):
        row = stats_start + offset
        ws.cell(row=row, column=1, value=label).font = BOLD
        for col, mult in enumerate(["EV/EBITDA", "EV/Sales", "P/E"], start=2):
            cell = ws.cell(row=row, column=col, value=getattr(by_name[mult], attr))
            cell.number_format = NUM
    implied_start = stats_start + 4
    _header_row(ws, implied_start, ["Implied per share", "Low (Q1)", "Mid", "High (Q3)"])
    for i, implied in enumerate(comps_result.implied, start=1):
        row = implied_start + i
        ws.cell(row=row, column=1, value=implied.multiple).font = BOLD
        for col, value in enumerate([implied.low, implied.mid, implied.high], start=2):
            cell = ws.cell(row=row, column=col, value=value)
            cell.number_format = PER_SHARE


def write_workbook(
    path: str | Path,
    assumptions: Assumptions,
    wacc_result: WACCResult,
    dcf_result: DCFResult,
    table: SensitivityTable,
    comps_result: CompsResult,
) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    wb = Workbook()
    _assumptions_sheet(wb, assumptions, wacc_result)
    _dcf_sheet(wb, dcf_result, assumptions)
    _sensitivity_sheet(wb, table)
    _comps_sheet(wb, comps_result, assumptions)
    wb.save(path)
    return path
