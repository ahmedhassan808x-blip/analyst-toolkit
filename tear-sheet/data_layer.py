"""
Tear sheet data layer.
Pulls company profile, 4-year financial trends, and peer valuation
multiples from Yahoo Finance.
"""

import pandas as pd


def _safe(d: dict, key, default=None):
    v = d.get(key)
    if v is None or (isinstance(v, float) and pd.isna(v)):
        return default
    return v


def get_profile(ticker: str) -> dict:
    import yfinance as yf
    info = yf.Ticker(ticker).info or {}
    return {
        "ticker": ticker,
        "name": _safe(info, "shortName", ticker),
        "sector": _safe(info, "sector", "n/a"),
        "industry": _safe(info, "industry", "n/a"),
        "description": _safe(info, "longBusinessSummary", "n/a"),
        "market_cap": _safe(info, "marketCap"),
        "price": _safe(info, "currentPrice"),
        "52w_high": _safe(info, "fiftyTwoWeekHigh"),
        "52w_low": _safe(info, "fiftyTwoWeekLow"),
        "pe_trailing": _safe(info, "trailingPE"),
        "pe_forward": _safe(info, "forwardPE"),
        "ev_ebitda": _safe(info, "enterpriseToEbitda"),
        "ps": _safe(info, "priceToSalesTrailing12Months"),
        "fcf": _safe(info, "freeCashflow"),
        "roe": _safe(info, "returnOnEquity"),
        "debt_to_equity": _safe(info, "debtToEquity"),
        "dividend_yield": _safe(info, "dividendYield"),
        "analyst_target": _safe(info, "targetMeanPrice"),
        "recommendation": _safe(info, "recommendationKey", "n/a"),
    }


def get_financial_trends(ticker: str) -> pd.DataFrame:
    """Annual revenue, gross/operating/net income + margins, last ~4 years."""
    import yfinance as yf
    t = yf.Ticker(ticker)
    inc = t.income_stmt  # columns = fiscal year end dates, rows = line items
    if inc is None or inc.empty:
        return pd.DataFrame()

    def row(name):
        return inc.loc[name] if name in inc.index else pd.Series(dtype=float)

    df = pd.DataFrame({
        "revenue": row("Total Revenue"),
        "gross_profit": row("Gross Profit"),
        "operating_income": row("Operating Income"),
        "net_income": row("Net Income"),
    })
    df = df.sort_index()  # oldest -> newest
    df.index = [d.strftime("%Y") if hasattr(d, "strftime") else str(d)
                for d in df.index]

    df["gross_margin"] = df["gross_profit"] / df["revenue"]
    df["op_margin"] = df["operating_income"] / df["revenue"]
    df["net_margin"] = df["net_income"] / df["revenue"]
    df["rev_growth"] = df["revenue"].pct_change()
    return df


def get_peer_multiples(tickers: list[str]) -> pd.DataFrame:
    """Valuation multiples for a peer group."""
    import yfinance as yf
    rows = []
    for tk in tickers:
        info = yf.Ticker(tk).info or {}
        rows.append({
            "ticker": tk,
            "name": _safe(info, "shortName", tk),
            "mkt_cap_$bn": round(_safe(info, "marketCap", 0) / 1e9, 1),
            "P/E (fwd)": _safe(info, "forwardPE"),
            "EV/EBITDA": _safe(info, "enterpriseToEbitda"),
            "P/S": _safe(info, "priceToSalesTrailing12Months"),
            "Rev growth": _safe(info, "revenueGrowth"),
            "Op margin": _safe(info, "operatingMargins"),
        })
    return pd.DataFrame(rows).set_index("ticker")
