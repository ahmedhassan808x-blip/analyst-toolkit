# AI Tear Sheet Generator

Generates a one-page equity tear sheet for any ticker: business profile, 4-year financial trends with margins, valuation vs. peers, and an AI-written bull case / bear case / key research questions. This mirrors the "rapid triage" stage of a fund analyst's workflow — the one-pager that decides whether an idea deserves a deep dive.

## Setup

```bash
pip3 install pandas yfinance tabulate anthropic
```

The AI analysis section needs an Anthropic API key (the tool works without one — you just get a data-only tear sheet):
1. Create a key at https://console.anthropic.com (Claude API docs: https://docs.claude.com/en/api/overview)
2. In this folder, create a file named `.env` containing:
   ```
   ANTHROPIC_API_KEY=sk-ant-your-key-here
   ```
   (Never share this key or commit it to GitHub.)

## Run

```bash
python3 tearsheet.py ADBE
python3 tearsheet.py NVDA --peers AMD,AVGO,INTC
python3 tearsheet.py 2222.SR --peers 2010.SR,1120.SR   # works on Tadawul too
```

Output: `TICKER_tearsheet.md` — open in VS Code (Cmd+Shift+V for preview), Obsidian, or any markdown viewer.

## How the AI layer works (interview talking point)

The prompt forces discipline that mirrors real research standards:
- **"Use ONLY this data, do not invent numbers"** — grounds the LLM in verified figures instead of its training memory (which may be stale or wrong).
- **Every bullet must cite a specific number** — makes claims checkable.
- **"Key Questions" section asks what the data CANNOT tell us** — teaches the difference between screen-level info and true diligence (competitive moats, management quality, trend durability).
- The output is labeled AI-generated and instructs verification — same as a junior analyst's draft going to a senior for review.

## Known limitations

- Yahoo data gaps: some tickers miss fields (especially non-US). The sheet renders "n/a" rather than failing.
- Peer selection is manual — choosing the *right* comps is analyst judgment; the tool won't do it for you (by design).
- The AI sees only the numbers you feed it — no news, no filings, no calls. That's Tool 3's job.

## v2 ideas

- Pipe screener's top 10 in automatically: one command → 10 tear sheets
- Add quarterly trends and segment revenue breakdown
- Export to PDF for a portfolio-ready look
