"""
Pure-Python valuation calculator — the same math as the Excel model,
used by the dashboard page for interactive display. (The Excel download
still uses model_builder, so the two stay consistent by construction:
both implement: growth/margin fade -> FCFF -> WACC discounting -> Gordon TV.)
"""

from dataclasses import dataclass, field

MM = 1e6


@dataclass
class Assumptions:
    g_y1: float
    g_y5: float = 0.03
    margin_y1: float = 0.20
    margin_y5: float = 0.20
    tax: float = 0.21
    dna_pct: float = 0.04
    capex_pct: float = 0.04
    nwc_pct: float = 0.10
    rf: float = 0.042
    erp: float = 0.05
    kd: float = 0.05
    debt_w: float = 0.10
    g_term: float = 0.025


def default_assumptions(tgt: dict) -> Assumptions:
    rev = tgt["revenue"]
    g1 = (rev[-1] / rev[-2] - 1) if len(rev) >= 2 else 0.05
    margin = (tgt["ebit"][-1] / rev[-1]) if tgt.get("ebit") and rev else 0.20
    dna = (tgt["dna"][-1] / rev[-1]) if tgt.get("dna") and rev else 0.04
    return Assumptions(g_y1=round(g1, 3), margin_y1=round(margin, 3),
                       margin_y5=round(margin, 3), dna_pct=round(dna, 3),
                       capex_pct=round(dna, 3), tax=tgt.get("tax_rate_hint", 0.21))


def wacc(a: Assumptions, beta: float) -> float:
    ke = a.rf + beta * a.erp
    return (1 - a.debt_w) * ke + a.debt_w * a.kd * (1 - a.tax)


def dcf(tgt: dict, a: Assumptions) -> dict:
    rev0 = tgt["revenue"][-1] / MM
    w = wacc(a, tgt.get("beta") or 1.0)
    years, revs, fcfs = [], [], []
    prev_rev = rev0
    rows = {"growth": [], "revenue": [], "margin": [], "ebit": [],
            "nopat": [], "dna": [], "capex": [], "dnwc": [], "fcf": []}
    for t in range(1, 6):
        g = a.g_y1 + (a.g_y5 - a.g_y1) * (t - 1) / 4
        m = a.margin_y1 + (a.margin_y5 - a.margin_y1) * (t - 1) / 4
        rev = prev_rev * (1 + g)
        ebit = rev * m
        nopat = ebit * (1 - a.tax)
        dna = rev * a.dna_pct
        capex = rev * a.capex_pct
        dnwc = (rev - prev_rev) * a.nwc_pct
        fcf = nopat + dna - capex - dnwc
        for k, v in [("growth", g), ("revenue", rev), ("margin", m),
                     ("ebit", ebit), ("nopat", nopat), ("dna", dna),
                     ("capex", -capex), ("dnwc", -dnwc), ("fcf", fcf)]:
            rows[k].append(v)
        prev_rev = rev
        fcfs.append(fcf)

    pv_fcf = sum(f / (1 + w) ** (i + 1) for i, f in enumerate(fcfs))
    tv = fcfs[-1] * (1 + a.g_term) / (w - a.g_term) if w > a.g_term else float("nan")
    pv_tv = tv / (1 + w) ** 5
    ev = pv_fcf + pv_tv
    equity = ev - tgt["net_debt"] / MM
    shares_mm = (tgt["shares"] or 0) / MM
    per_share = equity / shares_mm if shares_mm else float("nan")
    return {"wacc": w, "rows": rows, "pv_fcf": pv_fcf, "tv": tv, "pv_tv": pv_tv,
            "ev": ev, "equity": equity, "per_share": per_share,
            "price": tgt["price"],
            "upside": per_share / tgt["price"] - 1 if tgt["price"] else float("nan")}


def sensitivity(tgt: dict, a: Assumptions) -> dict:
    """5x5 grid: WACC (rows, ±1%) x terminal g (cols, ±0.5%) -> per share."""
    base_w = wacc(a, tgt.get("beta") or 1.0)
    fcfs = dcf(tgt, a)["rows"]["fcf"]
    shares_mm = (tgt["shares"] or 0) / MM
    nd = tgt["net_debt"] / MM
    ws = [base_w + k * 0.01 for k in range(-2, 3)]
    gs = [a.g_term + k * 0.005 for k in range(-2, 3)]
    grid = []
    for w in ws:
        row = []
        for g in gs:
            if w <= g:
                row.append(float("nan")); continue
            pv = sum(f / (1 + w) ** (i + 1) for i, f in enumerate(fcfs))
            tv = fcfs[-1] * (1 + g) / (w - g) / (1 + w) ** 5
            row.append(((pv + tv) - nd) / shares_mm if shares_mm else float("nan"))
        grid.append(row)
    return {"wacc_axis": ws, "g_axis": gs, "grid": grid}


def _quartiles(vals):
    v = sorted(x for x in vals if x is not None and x == x and x > 0)
    if len(v) < 2:
        return None, None, None

    def q(p):
        idx = p * (len(v) - 1)
        lo, hi = int(idx), min(int(idx) + 1, len(v) - 1)
        return v[lo] + (v[hi] - v[lo]) * (idx - lo)
    return q(0.25), q(0.5), q(0.75)


def comps_implied(tgt: dict, peers: list[dict]) -> list[dict]:
    """Implied per-share ranges from peer multiple quartiles (excl. target)."""
    others = [p for p in peers if p["ticker"] != tgt["ticker"]]
    shares_mm = (tgt["shares"] or 0) / MM
    nd = tgt["net_debt"] / MM
    out = []
    specs = [("EV/EBITDA", "ev_ebitda", tgt["ebitda"][-1] / MM, True),
             ("EV/Revenue", "ev_revenue", tgt["revenue"][-1] / MM, True),
             ("P/E", "pe_fwd", tgt["net_income"][-1] / MM, False)]
    for label, key, metric, is_ev in specs:
        q1, med, q3 = _quartiles([p.get(key) for p in others])
        if q1 is None or not shares_mm or metric <= 0:
            continue

        def ps(mult):
            val = mult * metric
            return (val - nd) / shares_mm if is_ev else val / shares_mm
        out.append({"method": f"Comps: {label} (25th–75th)",
                    "low": ps(q1), "mid": ps(med), "high": ps(q3)})
    return out


def football_field(tgt: dict, d: dict, sens: dict, comps: list[dict]) -> list[dict]:
    rows = [{"method": "52-week range", "low": tgt["52w_low"], "high": tgt["52w_high"]}]
    rows += [{"method": c["method"], "low": c["low"], "high": c["high"]} for c in comps]
    flat = [x for r in sens["grid"] for x in r if x == x]
    if flat:
        rows.append({"method": "DCF (sensitivity min–max)",
                     "low": min(flat), "high": max(flat)})
    return rows
