"""Optional live-data loader (yfinance).

The toolkit never bundles or redistributes vendor market data. This module
pulls statements at runtime through the user's own yfinance access, purely as
a convenience for populating an assumptions file. Install with:

    pip install "valuation-toolkit[live]"
"""

from __future__ import annotations


def fetch_snapshot(ticker: str) -> dict:
    """Fetch a rough financial snapshot for `ticker` via yfinance.

    Returns a dict shaped like the `company` / `comps.target_metrics`
    sections of an assumptions file. Figures are trailing (LTM-ish) and
    should be reviewed by a human before use — this is a starting point,
    not a data pipeline.
    """
    try:
        import yfinance as yf
    except ImportError as exc:
        raise RuntimeError(
            "yfinance is not installed; run: pip install 'valuation-toolkit[live]'"
        ) from exc

    info = yf.Ticker(ticker).info
    millions = 1e6

    def m(key: str) -> float | None:
        value = info.get(key)
        return value / millions if value is not None else None

    return {
        "company": {
            "name": info.get("longName", ticker),
            "ticker": ticker,
            "currency": info.get("financialCurrency", "USD"),
            "shares_outstanding_m": m("sharesOutstanding"),
            "net_debt_m": (
                (info.get("totalDebt", 0) - info.get("totalCash", 0)) / millions
                if info.get("totalDebt") is not None
                else None
            ),
        },
        "target_metrics": {
            "ebitda_m": m("ebitda"),
            "sales_m": m("totalRevenue"),
            "net_income_m": m("netIncomeToCommon"),
        },
    }
