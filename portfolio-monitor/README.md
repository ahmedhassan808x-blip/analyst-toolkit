# Portfolio Monitor — Morning Brief

One command each morning. For every name on your watchlist it checks: price action (1d/5d, distance from highs, volume spikes), **new SEC filings since your last run** (8-Ks are material events — often the first public signal of news), and latest headlines. An optional AI triage layer reads it all against your *written thesis* and tells you what actually needs attention — and when a price move might be tempting you into an emotional decision.

## The core idea (this is the interview story)

Every name in `watchlist.py` carries a **thesis written before entry**. The monitor never asks "is it up or down?" — it asks "*did anything happen that bears on the thesis?*" That's the discipline that separates investing from reacting, and the tool enforces it structurally: the AI triage receives your thesis alongside the data and judges news against it, including a "Discipline Check" that calls out panic-sell or FOMO temptations.

The `state.json` file remembers which filings you've already seen, so an 8-K is flagged exactly once — the day it appears.

## Setup

```bash
pip3 install pandas yfinance requests anthropic
```

- Copy your `.env` (API key) into this folder — same as the other tools. Works without it (data-only brief, no triage).
- Edit `watchlist.py`: your tickers, your theses, your entry prices, your alert thresholds. Check the `USER_AGENT` has your real name/email (SEC requirement).

## Run

```bash
python3 monitor.py
```

Output: `morning_brief.md` + a terminal alert summary. Takes ~10 seconds per ticker.

**Make it a habit:** run it with your morning coffee, before opening any price app. Read the triage first, prices second. (Later we can schedule it to run automatically and email you — that's a v2.)

## Known limitations

- SEC filings work for US-listed names only; non-US tickers just skip that section.
- Yahoo news is shallow (3 headlines) and sometimes noisy — treat it as a "something happened" signal, not coverage.
- An 8-K flag tells you a filing exists, not what's in it — click through, or run the filings analyzer on it. Item codes help: 2.02 = earnings results, 5.02 = executive departures/appointments, 1.01 = material agreements, 4.02 = non-reliance on past financials (this one is a fire alarm).
- Not a trading system. It's an attention-direction system.

## Paper-trading discipline (the "proof it works" part, done right)

1. Every name gets its thesis written here BEFORE any money moves.
2. Log every decision (buy/pass/sell) with a date and one paragraph of reasoning — a simple `journal.md` works.
3. Review monthly: what did you get wrong, and was it process or luck?
4. Small sizes. The track record that impresses a PM is the documented process, not the return number — a 6-month P&L is statistically noise and they know it.

## v2 ideas

- Schedule via cron/launchd for a true automated 7am brief
- Email/Telegram delivery
- Earnings-date awareness ("ADBE reports in 3 days")
- Auto-run the filings analyzer red-flag scan on any new 10-Q/10-K
