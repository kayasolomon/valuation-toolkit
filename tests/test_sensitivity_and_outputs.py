"""Sensitivity-table behaviour plus smoke tests for report and Excel output."""

import math

from openpyxl import load_workbook

from valuation_toolkit import comps, dcf, excel, report, sensitivity, wacc


def test_sensitivity_monotonic(toy):
    table = sensitivity.build(toy, base_wacc=0.10, steps=2)
    center = table.per_share[2][2]
    # lower WACC (row 0) → higher value; higher terminal growth (col 4) → higher value
    assert table.per_share[0][2] > center > table.per_share[4][2]
    assert table.per_share[2][4] > center > table.per_share[2][0]


def test_sensitivity_center_matches_base_case(toy):
    table = sensitivity.build(toy, base_wacc=0.10, steps=1)
    base = dcf.run(toy, wacc=0.10).value_per_share
    assert abs(table.per_share[1][1] - base) < 1e-9


def test_sensitivity_nan_when_gordon_undefined(toy):
    # Growth pushed above WACC in the extreme corner → NaN, not a crash.
    table = sensitivity.build(toy, base_wacc=0.03, wacc_step=0.005, growth_step=0.02, steps=2)
    assert any(math.isnan(v) for row in table.per_share for v in row)


def _full_run(assumptions):
    wacc_result = wacc.build(assumptions.wacc, assumptions.dcf.tax_rate)
    rate = wacc_result.wacc
    dcf_results = {"base": dcf.run(assumptions, rate)}
    for name in assumptions.scenarios:
        dcf_results[name] = dcf.run(assumptions, rate, scenario=name)
    table = sensitivity.build(assumptions, base_wacc=rate)
    comps_result = comps.run(assumptions)
    return wacc_result, dcf_results, table, comps_result


def test_report_renders(meridian):
    wacc_result, dcf_results, table, comps_result = _full_run(meridian)
    text = report.render(meridian, wacc_result, dcf_results, table, comps_result)
    assert "Meridian Retail plc" in text
    assert "WACC" in text and "Football field" in text
    assert "not investment advice" in text


def test_excel_workbook_sheets(meridian, tmp_path):
    wacc_result, dcf_results, table, comps_result = _full_run(meridian)
    path = excel.write_workbook(
        tmp_path / "meridian.xlsx", meridian, wacc_result, dcf_results["base"], table, comps_result
    )
    wb = load_workbook(path)
    assert wb.sheetnames == ["Assumptions", "DCF Model", "Sensitivity", "Comps"]
    dcf_sheet = wb["DCF Model"]
    assert dcf_sheet["A2"].value == "Revenue"
    assert abs(dcf_sheet["B2"].value - 1250.0 * 1.06) < 1e-6
