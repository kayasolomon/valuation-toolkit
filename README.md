# valuation-toolkit

![tests](https://github.com/kayasolomon/valuation-toolkit/actions/workflows/tests.yml/badge.svg)

**Institutional-style DCF and trading-comps valuation in Python — driver-based forecasts, a proper WACC build-up, sensitivity tables, and a formatted Excel workbook, from one YAML file.**

Most "DCF in Python" examples are toy scripts with hard-coded numbers. This toolkit is structured the way an analyst actually builds a valuation: assumptions live in a reviewable YAML file, the model is driver-based (revenue growth, margins, capex, working capital), the discount rate is built up via CAPM rather than guessed, and the terminal value is cross-checked two ways. It ships with a fully worked example company so you can run a complete valuation — terminal report, football field, Excel workbook — in under five minutes.

## Features

- **FCFF DCF model**: driver-based five-line forecast (revenue → EBITDA → NOPAT → FCFF), year-end discounting, EV → equity → per-share bridge.
- **WACC build-up**: CAPM cost of equity (risk-free + β × ERP + size premium), after-tax cost of debt, target capital-structure weights.
- **Terminal value done honestly**: Gordon growth *and* an exit-multiple cross-check, with the implied exit multiple reported so you can see whether your assumptions agree with each other.
- **Scenarios**: base / bull / bear via growth and margin deltas in the assumptions file.
- **Sensitivity table**: value per share across WACC × terminal growth.
- **Trading comps**: peer EV/EBITDA, EV/Sales, and P/E multiples → quartile bands → implied per-share ranges.
- **Two outputs**: a clean terminal report with a text football field, and a formatted Excel workbook (Assumptions, DCF Model, Sensitivity, Comps sheets).
- **Formulas in docstrings, hand-calculated values in tests** — the maths is inspectable and verified, not buried.
- **Optional live data**: a yfinance loader (`pip install "valuation-toolkit[live]"`) can pull a company snapshot through your own data access. No market data is bundled.

## 5-minute quickstart

```bash
git clone <this-repo> && cd valuation-toolkit
pip install -e .

# Full valuation of the bundled (fictional) example company:
valuation-toolkit examples/meridian_retail.yaml

# Also write the Excel workbook:
valuation-toolkit examples/meridian_retail.yaml --excel reports/meridian.xlsx

# Your own company: copy the example, edit the drivers, re-run
cp examples/meridian_retail.yaml mycompany.yaml
```

## Example output

Real output from the bundled example (`Meridian Retail plc` — entirely fictional financials):

```
──────────────────────────────────────────────────────────────────────────
Valuation summary — Meridian Retail plc (MRDN (fictional))
──────────────────────────────────────────────────────────────────────────
WACC build-up
  Cost of equity (CAPM)       10.57%
  Cost of debt (after tax)     4.35%
  Weights (E / D)            70% / 30%
  WACC                         8.71%

DCF (FCFF) — per-share values by scenario
  base         GBP 2.17
  bull         GBP 2.74
  bear         GBP 1.44

  Base EV 1,522m − net debt 610m = equity 912m
  Terminal value is 74% of EV (Gordon at g=2.0%; implied exit EV/EBITDA 7.4x vs 7.5x assumption)

Sensitivity — value per share (GBP), WACC × terminal growth
  WACC \ g∞     1.00%    1.50%    2.00%    2.50%    3.00%
     7.71%      2.30     2.54     2.82     3.15     3.56
     8.21%      2.03     2.23     2.47     2.74     3.07
     8.71%      1.80     1.97     2.17     2.40     2.67
     9.21%      1.60     1.75     1.92     2.11     2.34
     9.71%      1.42     1.55     1.69     1.86     2.05

Football field — implied value per share (GBP)
  DCF (bear/base/bull)        1.44          ├─────────────●─────────┤    2.74
  Comps EV/EBITDA (IQR)       1.42          ├───●───────┤                2.07
  Comps EV/Sales (IQR)        0.93 ├───●─┤                               1.27
  Comps P/E (IQR)             1.86                  ├──●───┤             2.24
                           (● = midpoint; scale 0.93–2.74)
──────────────────────────────────────────────────────────────────────────
```

## Architecture

Assumptions are loaded once into typed dataclasses (`inputs.py`) and every model module — `wacc`, `dcf`, `comps`, `sensitivity` — is a pure function of those inputs, so results are deterministic, easy to test, and safe to grid-search (the sensitivity table is literally the DCF re-run over a WACC × growth grid). Formulas are stated in docstrings next to the code that implements them, and the test suite pins them to hand-calculated fixtures (e.g. a one-year toy company where every line item is checkable on paper). Output rendering (terminal report, Excel workbook) is kept strictly separate from the models. The valuation logic never touches the network; the optional yfinance loader is a convenience for drafting an assumptions file, not a dependency.

## Demo scope vs custom build

This repo is a working demo — roughly 70% of a client engagement. The rest is where it gets built around your business:

| This demo | A custom build for your business |
|---|---|
| One worked example, synthetic financials | Your company's actual drivers, modelled with you |
| Manual YAML assumptions | Live data pipelines (market data, your accounting exports) |
| Terminal report + Excel workbook | Board-pack PDF output, branded and chart-driven |
| Point estimates + 2-way sensitivity | Monte Carlo simulation on key drivers |
| DCF + trading comps | LBO models, merger models, precedent transactions |
| Single company | Portfolio / screening runs across a watchlist |

## Disclaimer

This software is educational and illustrative. It is **not** investment advice, an investment recommendation, or a research report, and its outputs should not be relied on for investment decisions. The bundled example company, its financials, and its peer set are entirely fictional. No vendor market data is bundled or redistributed; the optional yfinance loader fetches data at runtime through your own access, subject to that provider's terms.

---

**Want this adapted and deployed for your business?** I build custom versions — [kayasolomon.tech](https://kayasolomon.tech)
