"""
Data fetching layer.
Pulls fundamentals + price history from Yahoo Finance via yfinance,
computes the raw metrics the scoring engine needs, and caches results
to disk so repeated runs are fast.
"""

import json
import os
import time
from datetime import datetime, timedelta

import pandas as pd

CACHE_DIR = "cache"
CACHE_MAX_AGE_HOURS = 24


def _cache_path(ticker: str) -> str:
    return os.path.join(CACHE_DIR, f"{ticker}.json")


def _load_cache(ticker: str):
    path = _cache_path(ticker)
    if not os.path.exists(path):
        return None
    age = time.time() - os.path.getmtime(path)
    if age > CACHE_MAX_AGE_HOURS * 3600:
        return None
    with open(path) as f:
        return json.load(f)


def _save_cache(ticker: str, data: dict):
    os.makedirs(CACHE_DIR, exist_ok=True)
    with open(_cache_path(ticker), "w") as f:
        json.dump(data, f)


def _safe(d: dict, key: str):
    """Get a value from yfinance info dict, treating 0/None/missing safely."""
    v = d.get(key)
    if v is None or (isinstance(v, float) and pd.isna(v)):
        return None
    return v


def fetch_ticker_metrics(ticker: str) -> dict:
    """
    Fetch one ticker's raw metrics. Returns a dict of metric -> value
    (values may be None when Yahoo doesn't provide them).
    """
    cached = _load_cache(ticker)
    if cached is not None:
        return cached

    import yfinance as yf  # imported here so mock tests don't need it

    t = yf.Ticker(ticker)
    info = t.info or {}

    # --- Fundamentals from the info dict -------------------------------
    market_cap = _safe(info, "marketCap")
    fcf = _safe(info, "freeCashflow")
    ev = _safe(info, "enterpriseValue")
    ebitda = _safe(info, "ebitda")

    metrics = {
        "ticker": ticker,
        "name": _safe(info, "shortName") or ticker,
        "sector": _safe(info, "sector") or "Unknown",
        "market_cap": market_cap,
        "price": _safe(info, "currentPrice"),
        # Value
        "fcf_yield": (fcf / market_cap) if fcf and market_cap else None,
        "earnings_yield": (1 / info["trailingPE"]) if _safe(info, "trailingPE") else None,
        "ev_to_ebitda": (ev / ebitda) if ev and ebitda and ebitda > 0 else None,
        # Quality
        "roe": _safe(info, "returnOnEquity"),
        "operating_margin": _safe(info, "operatingMargins"),
        "debt_to_equity": (_safe(info, "debtToEquity") / 100) if _safe(info, "debtToEquity") else None,
        # Growth
        "revenue_growth": _safe(info, "revenueGrowth"),
        "earnings_growth": _safe(info, "earningsGrowth"),
    }

    # --- Momentum from price history ------------------------------------
    try:
        hist = t.history(period="7mo")["Close"]
        if len(hist) > 130:
            metrics["return_6m"] = float(hist.iloc[-1] / hist.iloc[-126] - 1)
        else:
            metrics["return_6m"] = None
        if len(hist) > 65:
            metrics["return_3m"] = float(hist.iloc[-1] / hist.iloc[-63] - 1)
        else:
            metrics["return_3m"] = None
    except Exception:
        metrics["return_6m"] = None
        metrics["return_3m"] = None

    _save_cache(ticker, metrics)
    return metrics


def fetch_universe(tickers: list[str], verbose: bool = True) -> pd.DataFrame:
    """Fetch all tickers, returning a DataFrame (one row per ticker)."""
    rows = []
    for i, tk in enumerate(tickers, 1):
        if verbose:
            print(f"[{i}/{len(tickers)}] fetching {tk} ...", flush=True)
        try:
            rows.append(fetch_ticker_metrics(tk))
        except Exception as e:
            print(f"  ! failed on {tk}: {e}")
        time.sleep(0.3)  # be polite to Yahoo, avoid rate-limits
    return pd.DataFrame(rows).set_index("ticker")
