"""CLI: run the full valuation from an assumptions file."""

from __future__ import annotations

import argparse
import sys

from . import comps, dcf, excel, inputs, report, sensitivity, wacc


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="valuation-toolkit",
        description="DCF + trading comps from a YAML/JSON assumptions file.",
    )
    parser.add_argument("assumptions", help="path to assumptions .yaml/.json")
    parser.add_argument("--excel", metavar="PATH",
                        help="also write a formatted Excel workbook to PATH")
    parser.add_argument("--wacc", type=float, default=None,
                        help="override the discount rate (e.g. 0.09)")
    args = parser.parse_args(argv)

    assumptions = inputs.load(args.assumptions)
    wacc_result = wacc.build(assumptions.wacc, assumptions.dcf.tax_rate)
    discount_rate = args.wacc if args.wacc is not None else wacc_result.wacc

    dcf_results = {"base": dcf.run(assumptions, discount_rate)}
    for scenario in assumptions.scenarios:
        dcf_results[scenario] = dcf.run(assumptions, discount_rate, scenario=scenario)

    table = sensitivity.build(assumptions, base_wacc=discount_rate)
    comps_result = comps.run(assumptions)

    print(report.render(assumptions, wacc_result, dcf_results, table, comps_result))

    if args.excel:
        path = excel.write_workbook(
            args.excel, assumptions, wacc_result, dcf_results["base"], table, comps_result
        )
        print(f"\nExcel workbook written to {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
