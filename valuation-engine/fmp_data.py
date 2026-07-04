"""
Financial Modeling Prep (FMP) data layer — STABLE API.
Cloud-friendly alternative to Yahoo, used by the dashboard's Valuation page.
Free tier: 250 requests/day; accounts created after Aug 2025 must use
the /stable/ routes (legacy /api/v3 returns 403).

Key resolution: FMP_API_KEY env var, then .env file in this folder.
Free key: https://site.financialmodelingprep.com
"""

import os

import requests

BASE = "https://financialmodelingprep.com/stable"


def _key() -> str:
    k = os.environ.get("FMP_API_KEY")
    if k:
        return k
    here = os.path.dirname(os.path.abspath(__file__))
    env = os.path.join(here, ".env")
    if os.path.exists(env):
        for line in open(env):
            if line.strip().startswith("FMP_API_KEY"):
                return line.split("=", 1)[1].strip().strip('"').strip("'")
    raise RuntimeError("No FMP_API_KEY found (env var or .env file).")


def _get(path: str, **params):
    params["apikey"] = _key()
    r = requests.get(f"{BASE}/{path}", params=params, timeout=30)
    r.raise_for_status()
    data = r.json()
    if isinstance(data, dict) and data.get("Error Message"):
        raise RuntimeError(data["Error Message"])
    return data


def _f(d: dict, *keys, default=0.0):
    """First present numeric field among alternative key spellings."""
    for k in keys:
        v = d.get(k)
        if v is not None:
            try:
                return float(v)
            except (TypeError, ValueError):
                continue
    return default


def get_target_data_fmp(ticker: str) -> dict:
    prof = _get("profile", symbol=ticker)
    if not prof:
        raise RuntimeError(f"{ticker}: not found on FMP (US-listed tickers work best).")
    prof = prof[0]

    inc = _get("income-statement", symbol=ticker, limit=4)
    bs = _get("balance-sheet-statement", symbol=ticker, limit=1)
    if not inc:
        raise RuntimeError(f"{ticker}: no income statement data on FMP.")
    inc = sorted(inc, key=lambda x: x.get("date", ""))  # oldest -> newest

    years = [int(x["date"][:4]) for x in inc]
    revenue = [_f(x, "revenue") for x in inc]
    ebit = [_f(x, "operatingIncome") for x in inc]
    dna = [_f(x, "depreciationAndAmortization") for x in inc]
    ebitda = [_f(x, "ebitda", default=e + d0) for x, e, d0 in zip(inc, ebit, dna)]
    net_income = [_f(x, "netIncome") for x in inc]

    b = bs[0] if bs else {}
    total_debt = _f(b, "totalDebt")
    cash = _f(b, "cashAndShortTermInvestments", "cashAndCashEquivalents")

    price = _f(prof, "price")
    mkt_cap = _f(prof, "marketCap", "mktCap")
    shares = mkt_cap / price if price else None
    rng = (prof.get("range") or "0-0").split("-")

    return {
        "ticker": ticker.upper(),
        "name": prof.get("companyName", ticker),
        "price": price,
        "shares": shares,
        "beta": _f(prof, "beta", default=1.0) or 1.0,
        "total_debt": total_debt,
        "cash": cash,
        "net_debt": total_debt - cash,
        "tax_rate_hint": 0.21,
        "52w_low": float(rng[0] or 0),
        "52w_high": float(rng[-1] or 0),
        "years": years,
        "revenue": revenue,
        "ebit": ebit,
        "ebitda": ebitda,
        "dna": dna,
        "net_income": net_income,
    }


def get_peer_data_fmp(tickers: list[str]) -> list[dict]:
    """Trading multiples for peers, built from statements (stable routes)."""
    out = []
    for tk in tickers:
        try:
            prof = _get("profile", symbol=tk)
            inc = _get("income-statement", symbol=tk, limit=1)
            bs = _get("balance-sheet-statement", symbol=tk, limit=1)
        except Exception:
            continue
        if not prof or not inc:
            continue
        p, i = prof[0], inc[0]
        b = bs[0] if bs else {}
        mkt_cap = _f(p, "marketCap", "mktCap")
        net_debt = _f(b, "totalDebt") - _f(b, "cashAndShortTermInvestments",
                                           "cashAndCashEquivalents")
        ev = mkt_cap + net_debt if mkt_cap else None
        ebitda = _f(i, "ebitda",
                    default=_f(i, "operatingIncome") + _f(i, "depreciationAndAmortization"))
        revenue = _f(i, "revenue")
        ni = _f(i, "netIncome")
        out.append({
            "ticker": tk.upper(),
            "name": p.get("companyName", tk),
            "mkt_cap": mkt_cap or None,
            "ev": ev,
            "ev_ebitda": (ev / ebitda) if ev and ebitda > 0 else None,
            "ev_revenue": (ev / revenue) if ev and revenue > 0 else None,
            "pe_fwd": (mkt_cap / ni) if mkt_cap and ni > 0 else None,
        })
    return out
