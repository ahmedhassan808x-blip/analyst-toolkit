"""
Excel model builder.
Writes a live valuation model: Assumptions (blue inputs) -> Comps -> DCF ->
Summary with football-field chart. All calculations are Excel formulas so
the model recalculates when assumptions change.

Conventions (industry standard):
  blue font  = hardcoded input      black = formula      green = cross-sheet link
"""

from datetime import date

from openpyxl import Workbook
from openpyxl.chart import BarChart, Reference
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

BLUE = Font(name="Arial", size=10, color="0000FF")
BLACK = Font(name="Arial", size=10, color="000000")
GREEN = Font(name="Arial", size=10, color="008000")
BOLD = Font(name="Arial", size=10, bold=True)
TITLE = Font(name="Arial", size=12, bold=True)
HDR_FILL = PatternFill("solid", fgColor="1F3864")
HDR_FONT = Font(name="Arial", size=10, bold=True, color="FFFFFF")
THIN_TOP = Border(top=Side(style="thin"))

FMT_USD = '$#,##0;($#,##0);"-"'
FMT_PCT = "0.0%"
FMT_X = "0.0x"
FMT_PS = '$#,##0.00;($#,##0.00);"-"'
MM = 1e6  # model works in $mm


def _set(ws, cell, value, font=BLACK, fmt=None, bold=False):
    c = ws[cell]
    c.value = value
    c.font = BOLD if bold else font
    if fmt:
        c.number_format = fmt
    return c


def _widths(ws, widths):
    for col, w in widths.items():
        ws.column_dimensions[col].width = w


def build_assumptions(ws, tgt, n_hist):
    _set(ws, "A1", f"{tgt['name']} ({tgt['ticker']}) — Valuation Model", TITLE)
    _set(ws, "A2", f"All figures $mm unless noted. Built {date.today().isoformat()}. "
                   "Blue = input, Black = formula, Green = cross-sheet link.", BLACK)

    _set(ws, "A4", "Market Data", bold=True)
    _set(ws, "C4", f"Source: Yahoo Finance, {date.today().isoformat()}", BLACK)
    rows = [("Share price ($)", tgt["price"], FMT_PS),
            ("Shares outstanding (mm)", (tgt["shares"] or 0) / MM, FMT_USD),
            ("Net debt ($mm)", (tgt["net_debt"] or 0) / MM, FMT_USD),
            ("Beta", tgt["beta"], "0.00"),
            ("52-week low ($)", tgt["52w_low"], FMT_PS),
            ("52-week high ($)", tgt["52w_high"], FMT_PS)]
    for i, (label, val, fmt) in enumerate(rows, start=5):
        _set(ws, f"A{i}", label)
        _set(ws, f"B{i}", val, BLUE, fmt)

    _set(ws, "A12", "Historical Financials ($mm)", bold=True)
    _set(ws, "C12", "Source: company filings via Yahoo Finance", BLACK)
    _set(ws, "A13", "Fiscal year")
    for j, yr in enumerate(tgt["years"][-n_hist:]):
        _set(ws, f"{get_column_letter(3 + j)}13", str(yr), BOLD)
    items = [("Revenue", "revenue"), ("EBIT", "ebit"), ("EBITDA", "ebitda"),
             ("D&A", "dna"), ("Net income", "net_income")]
    for i, (label, key) in enumerate(items, start=14):
        _set(ws, f"A{i}", label)
        series = tgt.get(key, [])[-n_hist:]
        for j, v in enumerate(series):
            _set(ws, f"{get_column_letter(3 + j)}{i}", v / MM, BLUE, FMT_USD)

    # Derived defaults (as inputs the analyst should challenge)
    rev = tgt["revenue"][-n_hist:]
    g1 = (rev[-1] / rev[-2] - 1) if len(rev) >= 2 else 0.05
    margin = (tgt["ebit"][-1] / tgt["revenue"][-1]) if tgt.get("ebit") else 0.20
    dna_pct = (tgt["dna"][-1] / tgt["revenue"][-1]) if tgt.get("dna") else 0.04

    _set(ws, "A21", "Forecast Drivers (5-yr explicit period)", bold=True)
    drivers = [("Revenue growth — Year 1", round(g1, 3), FMT_PCT),
               ("Revenue growth — Year 5 (fade to)", 0.03, FMT_PCT),
               ("EBIT margin — Year 1", round(margin, 3), FMT_PCT),
               ("EBIT margin — Year 5", round(margin, 3), FMT_PCT),
               ("Tax rate", tgt["tax_rate_hint"], FMT_PCT),
               ("D&A (% of revenue)", round(dna_pct, 3), FMT_PCT),
               ("Capex (% of revenue)", round(dna_pct, 3), FMT_PCT),
               ("Change in NWC (% of Δrevenue)", 0.10, FMT_PCT)]
    for i, (label, val, fmt) in enumerate(drivers, start=22):
        _set(ws, f"A{i}", label)
        _set(ws, f"B{i}", val, BLUE, fmt)
        ws[f"B{i}"].fill = PatternFill("solid", fgColor="FFFF99")

    _set(ws, "A31", "WACC & Terminal Value Inputs", bold=True)
    wacc_in = [("Risk-free rate", 0.042, FMT_PCT),
               ("Equity risk premium", 0.05, FMT_PCT),
               ("Pre-tax cost of debt", 0.05, FMT_PCT),
               ("Debt / (Debt + Equity)", 0.10, FMT_PCT),
               ("Terminal growth (g)", 0.025, FMT_PCT)]
    for i, (label, val, fmt) in enumerate(wacc_in, start=32):
        _set(ws, f"A{i}", label)
        _set(ws, f"B{i}", val, BLUE, fmt)
        ws[f"B{i}"].fill = PatternFill("solid", fgColor="FFFF99")

    _widths(ws, {"A": 34, "B": 14, "C": 14, "D": 14, "E": 14, "F": 14, "G": 14})


def build_comps(ws, peers, hist_cols):
    _set(ws, "A1", "Trading Comparables", TITLE)
    _set(ws, "A2", f"Multiples snapshot — Source: Yahoo Finance, {date.today().isoformat()}")

    headers = ["Ticker", "Company", "Mkt Cap ($mm)", "EV ($mm)",
               "EV/EBITDA", "EV/Revenue", "P/E (fwd)"]
    for j, h in enumerate(headers):
        c = _set(ws, f"{get_column_letter(1 + j)}4", h)
        c.font = HDR_FONT
        c.fill = HDR_FILL

    r = 5
    first_peer, last_peer = r + 1, r + len(peers) - 1  # exclude target row 5
    for i, p in enumerate(peers):
        vals = [p["ticker"], p["name"],
                (p["mkt_cap"] or 0) / MM, (p["ev"] or 0) / MM,
                p["ev_ebitda"], p["ev_revenue"], p["pe_fwd"]]
        fmts = [None, None, FMT_USD, FMT_USD, FMT_X, FMT_X, FMT_X]
        for j, (v, f) in enumerate(zip(vals, fmts)):
            _set(ws, f"{get_column_letter(1 + j)}{r + i}", v, BLUE, f)
    stats_r = r + len(peers) + 1
    for k, (label, fn) in enumerate([
            ("Peer median", "MEDIAN"), ("Peer 25th pct", "QUARTILE.INC"),
            ("Peer 75th pct", "QUARTILE.INC")]):
        rr = stats_r + k
        _set(ws, f"B{rr}", label, bold=True)
        for col in ["E", "F", "G"]:
            rng = f"{col}{first_peer}:{col}{last_peer}"
            if fn == "MEDIAN":
                f = f"=MEDIAN({rng})"
            else:
                q = 1 if "25th" in label else 3
                f = f"=QUARTILE({rng},{q})"
            _set(ws, f"{col}{rr}", f, BLACK, FMT_X)
            if k == 0:
                ws[f"{col}{rr}"].border = THIN_TOP

    # Implied valuation block (links to Assumptions = green)
    last_hist = get_column_letter(2 + hist_cols)  # last historical column
    imp = stats_r + 4
    _set(ws, "A" + str(imp), "Implied Value per Share (target metrics × peer multiples)", bold=True)
    med, q1, q3 = stats_r, stats_r + 1, stats_r + 2

    rows = [
        ("EV/EBITDA", "E", f"Assumptions!{last_hist}16"),   # EBITDA
        ("EV/Revenue", "F", f"Assumptions!{last_hist}14"),  # Revenue
    ]
    rr = imp + 1
    _set(ws, f"C{rr - 1 + 1}", "", BLACK)
    hdrs = ["Method", "25th pct", "Median", "75th pct"]
    for j, h in enumerate(hdrs):
        c = _set(ws, f"{get_column_letter(1 + j)}{rr}", h)
        c.font = HDR_FONT; c.fill = HDR_FILL
    rr += 1
    for label, col, metric in rows:
        _set(ws, f"A{rr}", label)
        for j, srow in enumerate([q1, med, q3]):
            f = (f"=({col}{srow}*{metric}-Assumptions!B7)/Assumptions!B6")
            _set(ws, f"{get_column_letter(2 + j)}{rr}", f, GREEN, FMT_PS)
        rr += 1
    # P/E: applies to net income directly
    _set(ws, f"A{rr}", "P/E (fwd)")
    for j, srow in enumerate([q1, med, q3]):
        f = f"=(G{srow}*Assumptions!{last_hist}18)/Assumptions!B6"
        _set(ws, f"{get_column_letter(2 + j)}{rr}", f, GREEN, FMT_PS)

    _widths(ws, {"A": 14, "B": 26, "C": 14, "D": 14, "E": 12, "F": 12, "G": 12})
    return {"imp_first": imp + 2, "imp_last": rr}


def build_dcf(ws, hist_cols):
    last_hist = get_column_letter(2 + hist_cols)
    _set(ws, "A1", "Discounted Cash Flow (FCFF)", TITLE)

    _set(ws, "A3", "Forecast year", bold=True)
    for tcol, t in [("C", 1), ("D", 2), ("E", 3), ("F", 4), ("G", 5)]:
        _set(ws, f"{tcol}3", f"Year {t}", BOLD)

    # growth & margin fade (linear interpolation between Y1 and Y5 inputs)
    _set(ws, "A4", "Revenue growth")
    _set(ws, "A5", "Revenue ($mm)")
    _set(ws, "A6", "EBIT margin")
    _set(ws, "A7", "EBIT")
    _set(ws, "A8", "Taxes")
    _set(ws, "A9", "NOPAT")
    _set(ws, "A10", "(+) D&A")
    _set(ws, "A11", "(–) Capex")
    _set(ws, "A12", "(–) Δ NWC")
    _set(ws, "A13", "Unlevered FCF", bold=True)

    for i, col in enumerate(["C", "D", "E", "F", "G"]):
        t = i + 1
        _set(ws, f"{col}4",
             f"=Assumptions!$B$22+(Assumptions!$B$23-Assumptions!$B$22)*{t - 1}/4",
             BLACK, FMT_PCT)
        prev = f"Assumptions!{last_hist}14" if t == 1 else f"{chr(ord(col) - 1)}5"
        _set(ws, f"{col}5", f"={prev}*(1+{col}4)", BLACK, FMT_USD)
        _set(ws, f"{col}6",
             f"=Assumptions!$B$24+(Assumptions!$B$25-Assumptions!$B$24)*{t - 1}/4",
             BLACK, FMT_PCT)
        _set(ws, f"{col}7", f"={col}5*{col}6", BLACK, FMT_USD)
        _set(ws, f"{col}8", f"=-{col}7*Assumptions!$B$26", BLACK, FMT_USD)
        _set(ws, f"{col}9", f"={col}7+{col}8", BLACK, FMT_USD)
        _set(ws, f"{col}10", f"={col}5*Assumptions!$B$27", BLACK, FMT_USD)
        _set(ws, f"{col}11", f"=-{col}5*Assumptions!$B$28", BLACK, FMT_USD)
        prev_rev = f"Assumptions!{last_hist}14" if t == 1 else f"{chr(ord(col) - 1)}5"
        _set(ws, f"{col}12", f"=-({col}5-{prev_rev})*Assumptions!$B$29", BLACK, FMT_USD)
        _set(ws, f"{col}13", f"=SUM({col}9:{col}12)", BLACK, FMT_USD)
        ws[f"{col}13"].border = THIN_TOP

    _set(ws, "A15", "WACC", bold=True)
    _set(ws, "B15",
         "=(1-Assumptions!B35)*(Assumptions!B32+Assumptions!B8*Assumptions!B33)"
         "+Assumptions!B35*Assumptions!B34*(1-Assumptions!B26)",
         BLACK, FMT_PCT)
    _set(ws, "A16", "Discount factor")
    for i, col in enumerate(["C", "D", "E", "F", "G"]):
        _set(ws, f"{col}16", f"=1/(1+$B$15)^{i + 1}", BLACK, "0.000")
    _set(ws, "A17", "PV of FCF")
    for col in ["C", "D", "E", "F", "G"]:
        _set(ws, f"{col}17", f"={col}13*{col}16", BLACK, FMT_USD)

    calc = [
        ("Sum PV of FCF ($mm)", "=SUM(C17:G17)", FMT_USD, BLACK),
        ("Terminal value ($mm)", "=G13*(1+Assumptions!B36)/($B$15-Assumptions!B36)", FMT_USD, BLACK),
        ("PV of terminal value", "=B20*G16", FMT_USD, BLACK),
        ("Enterprise value ($mm)", "=B19+B21", FMT_USD, BLACK),
        ("(–) Net debt", "=-Assumptions!B7", FMT_USD, GREEN),
        ("Equity value ($mm)", "=B22+B23", FMT_USD, BLACK),
        ("Shares outstanding (mm)", "=Assumptions!B6", FMT_USD, GREEN),
        ("Implied value per share", "=B24/B25", FMT_PS, BLACK),
        ("Current price", "=Assumptions!B5", FMT_PS, GREEN),
        ("Upside / (downside)", "=B26/B27-1", FMT_PCT, BLACK),
    ]
    for i, (label, f, fmt, font) in enumerate(calc, start=19):
        _set(ws, f"A{i}", label, bold=(label.startswith(("Enterprise", "Implied"))))
        _set(ws, f"B{i}", f, font, fmt)

    # Sensitivity: WACC (rows) x terminal growth (cols), implied per share
    _set(ws, "A31", "Sensitivity — implied value per share", bold=True)
    _set(ws, "B32", "WACC \\ g", BOLD)
    for j, col in enumerate(["C", "D", "E", "F", "G"]):
        _set(ws, f"{col}32", f"=Assumptions!$B$36+{(j - 2)}*0.005", BLACK, FMT_PCT)
    for i in range(5):
        r = 33 + i
        _set(ws, f"B{r}", f"=$B$15+{(i - 2)}*0.01", BLACK, FMT_PCT)
        for col in ["C", "D", "E", "F", "G"]:
            w, g = f"$B{r}", f"{col}$32"
            pv = "+".join(f"{c}$13/(1+{w})^{k + 1}"
                          for k, c in enumerate(["C", "D", "E", "F", "G"]))
            tv = f"G$13*(1+{g})/({w}-{g})/(1+{w})^5"
            f = f"=(({pv}+{tv})-Assumptions!$B$7)/Assumptions!$B$6"
            _set(ws, f"{col}{r}", f, BLACK, FMT_PS)

    _widths(ws, {"A": 26, "B": 14, "C": 12, "D": 12, "E": 12, "F": 12, "G": 12})


def build_summary(ws, comps_rows):
    _set(ws, "A1", "Valuation Summary — Football Field", TITLE)
    _set(ws, "A2", "Implied value per share by methodology ($)")

    hdrs = ["Method", "Low", "High", "Range (chart)"]
    for j, h in enumerate(hdrs):
        c = _set(ws, f"{get_column_letter(1 + j)}4", h)
        c.font = HDR_FONT; c.fill = HDR_FILL

    imp_f = comps_rows["imp_first"]
    methods = [
        ("52-week trading range", "=Assumptions!B9", "=Assumptions!B10", GREEN),
        ("Comps: EV/EBITDA (25th–75th)", f"=Comps!B{imp_f}", f"=Comps!D{imp_f}", GREEN),
        ("Comps: EV/Revenue (25th–75th)", f"=Comps!B{imp_f + 1}", f"=Comps!D{imp_f + 1}", GREEN),
        ("Comps: P/E fwd (25th–75th)", f"=Comps!B{imp_f + 2}", f"=Comps!D{imp_f + 2}", GREEN),
        ("DCF (sensitivity min–max)", "=MIN(DCF!C33:G37)", "=MAX(DCF!C33:G37)", GREEN),
        ("DCF base case", "=DCF!B26*0.999", "=DCF!B26*1.001", GREEN),
        ("Current price", "=Assumptions!B5*0.999", "=Assumptions!B5*1.001", GREEN),
    ]
    for i, (label, lo, hi, font) in enumerate(methods, start=5):
        _set(ws, f"A{i}", label)
        _set(ws, f"B{i}", lo, font, FMT_PS)
        _set(ws, f"C{i}", hi, font, FMT_PS)
        _set(ws, f"D{i}", f"=C{i}-B{i}", BLACK, FMT_PS)

    last = 4 + len(methods)
    chart = BarChart()
    chart.type = "bar"           # horizontal
    chart.grouping = "stacked"
    chart.overlap = 100
    chart.title = "Football Field — Implied Value per Share ($)"
    chart.height, chart.width = 9, 20
    cats = Reference(ws, min_col=1, min_row=5, max_row=last)
    base = Reference(ws, min_col=2, min_row=4, max_row=last)   # Low = invisible base
    rng = Reference(ws, min_col=4, min_row=4, max_row=last)    # Range = visible bar
    chart.add_data(base, titles_from_data=True)
    chart.add_data(rng, titles_from_data=True)
    chart.series[0].graphicalProperties.noFill = True
    chart.series[1].graphicalProperties.solidFill = "1F3864"
    chart.legend = None
    chart.y_axis.delete = False
    ws.add_chart(chart, "F4")

    _widths(ws, {"A": 30, "B": 12, "C": 12, "D": 14})


def build_model(tgt, peers, out_path, n_hist=4):
    n_hist = min(n_hist, len(tgt["years"]))
    wb = Workbook()
    ws_a = wb.active
    ws_a.title = "Assumptions"
    build_assumptions(ws_a, tgt, n_hist)
    ws_c = wb.create_sheet("Comps")
    comps_rows = build_comps(ws_c, peers, n_hist)
    ws_d = wb.create_sheet("DCF")
    build_dcf(ws_d, n_hist)
    ws_s = wb.create_sheet("Summary")
    build_summary(ws_s, comps_rows)
    wb.save(out_path)
    return out_path
