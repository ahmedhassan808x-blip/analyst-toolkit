"""
Data layer for the valuation engine.
Pulls target company financials and peer multiples from Yahoo Finance.
All values returned in raw units (USD); the model converts to $mm.
"""

import pandas as pd


def _safe(d, key, default=None):
    v = d.get(key)
    if v is None or (isinstance(v, float) and pd.isna(v)):
        return default
    return v


def _row(df, name):
    return df.loc[name] if df is not None and name in df.index else None


def get_target_data(ticker: str) -> dict:
    """Everything the model needs about the target."""
    import yfinance as yf
    t = yf.Ticker(ticker)
    info = t.info or {}
    inc = t.income_stmt
    bs = t.balance_sheet

    # Historical annuals, oldest -> newest
    hist = {}
    if inc is not None and not inc.empty:
        for item, key in [("Total Revenue", "revenue"),
                          ("EBIT", "ebit"),
                          ("EBITDA", "ebitda"),
                          ("Net Income", "net_income")]:
            r = _row(inc, item)
            if r is not None:
                hist[key] = r.sort_index()
        # D&A: prefer explicit line, else EBITDA - EBIT
        dna = _row(inc, "Reconciled Depreciation")
        if dna is not None:
            hist["dna"] = dna.sort_index()
        elif "ebitda" in hist and "ebit" in hist:
            hist["dna"] = hist["ebitda"] - hist["ebit"]

    years = []
    if "revenue" in hist:
        years = [d.year if hasattr(d, "year") else str(d)
                 for d in hist["revenue"].index]

    def latest(name):
        s = hist.get(name)
        return float(s.iloc[-1]) if s is not None and len(s) else None

    total_debt = _safe(info, "totalDebt", 0.0)
    cash = _safe(info, "totalCash", 0.0)

    return {
        "ticker": ticker,
        "name": _safe(info, "shortName", ticker),
        "price": _safe(info, "currentPrice"),
        "shares": _safe(info, "sharesOutstanding"),
        "beta": _safe(info, "beta", 1.0),
        "total_debt": total_debt,
        "cash": cash,
        "net_debt": (total_debt or 0.0) - (cash or 0.0),
        "tax_rate_hint": 0.21,
        "52w_low": _safe(info, "fiftyTwoWeekLow"),
        "52w_high": _safe(info, "fiftyTwoWeekHigh"),
        "years": years,
        "revenue": [float(x) for x in hist.get("revenue", [])],
        "ebit": [float(x) for x in hist.get("ebit", [])],
        "ebitda": [float(x) for x in hist.get("ebitda", [])],
        "net_income": [float(x) for x in hist.get("net_income", [])],
        "dna": [float(x) for x in hist.get("dna", [])],
        # For NWC/capex we keep it simple: modeled as % of revenue in assumptions
    }


def get_peer_data(tickers: list[str]) -> list[dict]:
    """Trading multiples snapshot for the peer group (incl. the target)."""
    import yfinance as yf
    rows = []
    for tk in tickers:
        info = yf.Ticker(tk).info or {}
        rows.append({
            "ticker": tk,
            "name": _safe(info, "shortName", tk),
            "mkt_cap": _safe(info, "marketCap"),
            "ev": _safe(info, "enterpriseValue"),
            "ev_ebitda": _safe(info, "enterpriseToEbitda"),
            "ev_revenue": _safe(info, "enterpriseToRevenue"),
            "pe_fwd": _safe(info, "forwardPE"),
        })
    return rows
