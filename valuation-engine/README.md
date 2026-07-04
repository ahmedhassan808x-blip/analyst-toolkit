# Valuation Engine

One command → a **live Excel valuation model** for any US-listed company: trading comps, a 5-year FCFF DCF with WACC build-up and sensitivity analysis, and a football-field summary chart. Not a static export — a real model with formulas, where changing any assumption recalculates everything.

```bash
python3 valuation.py ADBE --peers CRM,MSFT,ORCL,INTU
```

Output: `ADBE_valuation.xlsx` with four tabs:

| Tab | Contents |
|---|---|
| **Assumptions** | Market data, historical financials, forecast drivers, WACC inputs. Blue font = inputs; yellow highlight = the assumptions an analyst should challenge first |
| **Comps** | Peer multiples (EV/EBITDA, EV/Revenue, P/E fwd), median and quartiles, implied value per share per multiple — live formulas |
| **DCF** | Revenue build with growth fade, margin bridge, NOPAT → unlevered FCF, discounting, Gordon terminal value, and a 5×5 WACC × terminal-growth sensitivity grid |
| **Summary** | Football field chart: implied per-share ranges from every method side-by-side against the 52-week range and current price |

## Conventions (the details bankers check)

- **Color standard:** blue = hardcoded input, black = formula, green = cross-sheet link — the universal financial modeling convention
- **All calculations are Excel formulas**, not Python-computed values. `=SUM(C17:G17)`, not `31892`. The model survives contact with an analyst.
- Negative numbers in parentheses, multiples as `0.0x`, units declared in headers ($mm)
- Every hardcode block carries its source and date
- Delivered with **zero formula errors** — verified by automated recalculation in testing

## Setup & run

```bash
pip3 install yfinance pandas openpyxl
python3 valuation.py NVDA --peers AMD,AVGO,QCOM
```

## Design decisions (interview talking points)

- **Growth fade, not flat growth**: Year-1 growth (seeded from actual trailing growth) linearly fades to a Year-5 rate — encoding mean reversion instead of extrapolating the recent past forever, a classic junior-DCF error.
- **The tool builds the model; the analyst owns the assumptions.** Defaults are deliberately visible, yellow-flagged, and easy to challenge. Peer selection stays manual because comp selection *is* the judgment.
- **Terminal value discipline**: Gordon growth with the g < WACC constraint explicit in the formula; the sensitivity grid shows exactly how much the answer depends on two assumptions nobody can actually know — which is the honest truth about every DCF.
- **Why per-share ranges, not point estimates**: the football field presents each method as a range (comps quartiles, DCF sensitivity min–max), because a valuation is an argument, not a number.

## Known limitations

- Yahoo Finance fundamentals: some fields missing/stale for some tickers (especially non-US); EBIT/D&A lines occasionally need the EBITDA−EBIT fallback the code applies
- NWC and capex modeled as % of revenue — simple by design; a deal model would build them from the balance sheet
- No mid-year convention, no stub periods, single-currency
- Forward P/E from Yahoo can be unreliable (verified this empirically vs. other sources — always sanity-check)

## v2 ideas

- Exit-multiple terminal value alongside Gordon (bankers show both)
- LBO quick-look tab (entry/exit multiple, leverage, IRR)
- Pull segment-level revenue for multi-segment builds
- Auto-generate a one-page PDF summary from the Summary tab
