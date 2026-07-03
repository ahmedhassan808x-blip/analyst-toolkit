"""
Monitoring collectors: prices/volume, new SEC filings, news headlines.
Each collector returns plain dicts; monitor.py assembles the brief.
"""

import json
import os
import time

import pandas as pd
import requests

from watchlist import USER_AGENT, FILING_FORMS, STATE_FILE

SEC_HEADERS = {"User-Agent": USER_AGENT, "Accept-Encoding": "gzip, deflate"}


# ---------------------------------------------------------------- state ----
def load_state() -> dict:
    if os.path.exists(STATE_FILE):
        return json.load(open(STATE_FILE))
    return {"seen_filings": []}


def save_state(state: dict):
    json.dump(state, open(STATE_FILE, "w"), indent=2)


# --------------------------------------------------------------- prices ----
def get_price_snapshot(ticker: str) -> dict:
    """1d / 5d moves, distance from 52w high, volume vs 3m average."""
    import yfinance as yf
    t = yf.Ticker(ticker)
    hist = t.history(period="3mo")
    if hist.empty or len(hist) < 6:
        return {"ticker": ticker, "error": "no price data"}

    close = hist["Close"]
    vol = hist["Volume"]
    price = float(close.iloc[-1])
    return {
        "ticker": ticker,
        "price": round(price, 2),
        "chg_1d": round((price / float(close.iloc[-2]) - 1) * 100, 2),
        "chg_5d": round((price / float(close.iloc[-6]) - 1) * 100, 2),
        "off_high_3m": round((price / float(close.max()) - 1) * 100, 1),
        "vol_vs_avg": round(float(vol.iloc[-1]) / float(vol.mean()), 1),
    }


# -------------------------------------------------------------- filings ----
def get_new_filings(ticker: str, state: dict, lookback: int = 12) -> list[dict]:
    """Recent filings of watched forms that we haven't flagged before."""
    time.sleep(0.15)
    try:
        r = requests.get("https://www.sec.gov/files/company_tickers.json",
                         headers=SEC_HEADERS, timeout=30)
        cik = None
        for e in r.json().values():
            if e["ticker"].upper() == ticker.upper():
                cik = str(e["cik_str"]).zfill(10)
                break
        if cik is None:
            return []  # non-US listing
        time.sleep(0.15)
        sub = requests.get(f"https://data.sec.gov/submissions/CIK{cik}.json",
                           headers=SEC_HEADERS, timeout=30).json()
    except Exception as e:
        return [{"ticker": ticker, "form": "ERROR", "date": "", "note": str(e)}]

    recent = sub["filings"]["recent"]
    out = []
    for i in range(min(lookback, len(recent["form"]))):
        form = recent["form"][i]
        if form not in FILING_FORMS:
            continue
        acc = recent["accessionNumber"][i]
        if acc in state["seen_filings"]:
            continue
        out.append({
            "ticker": ticker, "form": form,
            "date": recent["filingDate"][i],
            "items": recent.get("items", [""] * len(recent["form"]))[i],
            "url": (f"https://www.sec.gov/Archives/edgar/data/{int(cik)}/"
                    f"{acc.replace('-', '')}/{recent['primaryDocument'][i]}"),
            "accession": acc,
        })
    return out


# ----------------------------------------------------------------- news ----
def get_news(ticker: str, max_items: int = 3) -> list[dict]:
    import yfinance as yf
    try:
        raw = yf.Ticker(ticker).news or []
    except Exception:
        return []
    out = []
    for item in raw[:max_items]:
        content = item.get("content", item)  # yfinance schema varies
        title = content.get("title")
        if not title:
            continue
        out.append({
            "title": title,
            "publisher": (content.get("provider") or {}).get("displayName", "")
                         if isinstance(content.get("provider"), dict)
                         else content.get("publisher", ""),
            "url": (content.get("canonicalUrl") or {}).get("url", "")
                   if isinstance(content.get("canonicalUrl"), dict)
                   else content.get("link", ""),
        })
    return out
