# Equity Research Terminal (Dashboard)

A Streamlit web app that fronts all four tools — screener, tear sheet, filings analyzer, portfolio monitor — as one point-and-click research terminal. This is your interview demo piece.

## REQUIRED folder layout (do this first)

The dashboard calls the tools in their own folders, so all five must sit inside ONE parent folder:

```
analyst-toolkit/
├── stock-screener/
├── tear-sheet/
├── filings-analyzer/
├── portfolio-monitor/
└── dashboard/            <- this folder
```

In Terminal (one-time reorganization):

```bash
mkdir -p /Users/ahmed/analyst-toolkit
mv /Users/ahmed/Downloads/stock-screener /Users/ahmed/analyst-toolkit/
mv /Users/ahmed/Downloads/tear-sheet /Users/ahmed/analyst-toolkit/
mv /Users/ahmed/Downloads/filings-analyzer /Users/ahmed/analyst-toolkit/
mv /Users/ahmed/Downloads/portfolio-monitor /Users/ahmed/analyst-toolkit/
mv /Users/ahmed/Downloads/dashboard /Users/ahmed/analyst-toolkit/
```

(`mv` = move. Adjust paths if your folders live elsewhere.)

## Setup

```bash
pip3 install streamlit
```

## Run

```bash
cd /Users/ahmed/analyst-toolkit/dashboard
streamlit run app.py
```

Your browser opens automatically at `http://localhost:8501`. Stop the app with **Ctrl+C** in the Terminal.

## What each page does

- **1 · Screener** — runs the multi-factor screen, shows the ranked table with a color gradient and a factor-profile bar chart of the top 10.
- **2 · Tear Sheet** — type any ticker (+ optional peers), generates and renders the full tear sheet inline.
- **3 · Filings Analyzer** — ticker + form + mode (red-flag scan or risk diff), renders the report. US-listed only.
- **4 · Portfolio Monitor** — one click for the morning brief, rendered with the AI triage on top.
- **About** — the pitch: what this is, the workflow it replicates, and the design principle (tools direct attention; the human decides).

Each page also offers a download button for the generated report.

## Notes

- The tools still work standalone from the terminal — the dashboard just orchestrates them (it literally runs the same `python3 tool.py` commands for you).
- First screener run is slow (~1 min); later runs use the cache.
- If a page errors, expand "Run log" — it shows the tool's real terminal output, same as if you'd run it yourself.

## Demo script for interviews (60 seconds)

1. Open on the Screener page with results already loaded → "This ranks a universe on four factors; here's the composite."
2. Point at a divergence → "High value, low momentum — contrarian candidate. So I triage it:" → Tear Sheet page, show ADBE.
3. "The tear sheet raised AI-disruption risk, so I checked what management actually discloses:" → Filings page, show the risk-factor diff.
4. "And whatever makes the watchlist gets monitored daily against a written thesis:" → Monitor page.
5. Close: "Each stage is a standalone Python tool; the dashboard orchestrates them. Data from Yahoo and EDGAR, analysis layer on the Claude API, prompted to cite numbers and flag its own limitations."
