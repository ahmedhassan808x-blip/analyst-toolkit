"""
SEC EDGAR client.
Fetches filings straight from the SEC's free official API.

The SEC requires a User-Agent header identifying you (name + email).
Edit USER_AGENT below with your real details — it's a legal requirement
of their fair-access policy, not optional.
"""

import json
import os
import time

import requests

# EDIT THIS with your name and email (SEC fair-access requirement)
USER_AGENT = "Ahmed Eldemerdash ahmedhassan808x@gmail.com"

HEADERS = {"User-Agent": USER_AGENT, "Accept-Encoding": "gzip, deflate"}
CACHE_DIR = "cache"


def _get(url: str) -> requests.Response:
    time.sleep(0.15)  # SEC rate limit: max 10 req/sec — stay well under
    r = requests.get(url, headers=HEADERS, timeout=30)
    r.raise_for_status()
    return r


def get_cik(ticker: str) -> str:
    """Map a ticker to its SEC CIK number (cached)."""
    os.makedirs(CACHE_DIR, exist_ok=True)
    path = os.path.join(CACHE_DIR, "company_tickers.json")
    if not os.path.exists(path):
        data = _get("https://www.sec.gov/files/company_tickers.json").json()
        with open(path, "w") as f:
            json.dump(data, f)
    else:
        data = json.load(open(path))

    for entry in data.values():
        if entry["ticker"].upper() == ticker.upper():
            return str(entry["cik_str"]).zfill(10)
    raise ValueError(f"Ticker {ticker} not found on EDGAR (US-listed only).")


def list_filings(ticker: str, form: str = "10-K", count: int = 4) -> list[dict]:
    """Return the most recent filings of a given form type."""
    cik = get_cik(ticker)
    sub = _get(f"https://data.sec.gov/submissions/CIK{cik}.json").json()
    recent = sub["filings"]["recent"]

    out = []
    for i, f_type in enumerate(recent["form"]):
        if f_type == form:
            out.append({
                "form": f_type,
                "date": recent["filingDate"][i],
                "accession": recent["accessionNumber"][i].replace("-", ""),
                "primary_doc": recent["primaryDocument"][i],
                "cik": cik,
            })
        if len(out) >= count:
            break
    return out


def download_filing(filing: dict) -> str:
    """Download a filing's primary document; returns raw HTML (cached)."""
    os.makedirs(CACHE_DIR, exist_ok=True)
    path = os.path.join(CACHE_DIR, f"{filing['accession']}.html")
    if os.path.exists(path):
        return open(path, encoding="utf-8", errors="ignore").read()

    url = (f"https://www.sec.gov/Archives/edgar/data/"
           f"{int(filing['cik'])}/{filing['accession']}/{filing['primary_doc']}")
    html = _get(url).text
    with open(path, "w", encoding="utf-8") as f:
        f.write(html)
    return html
