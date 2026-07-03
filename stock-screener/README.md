# Stock Screener + Ranking Engine

A multi-factor stock screener that ranks a universe of stocks on Value, Quality, Growth, and Momentum — the same factor framework used by systematic and fundamental funds for idea generation.

## How it works

1. **Fetch** — pulls fundamentals and price history for every ticker in your universe from Yahoo Finance (cached for 24h so re-runs are instant).
2. **Filter** — drops names failing hard filters (min market cap, leverage caps, etc.).
3. **Score** — each metric is converted to a percentile rank (0–100) *within the universe*, so all metrics live on the same scale and outliers can't distort results. Metric ranks combine into 4 factor scores, which combine into a weighted composite.
4. **Rank & export** — prints the top 10 and saves a formatted Excel watchlist with the full factor breakdown.

## Setup (one time)

```bash
pip install pandas yfinance openpyxl
```

## Run

```bash
python screener.py
```

Output: `screener_output.xlsx` — ranked list with color-scaled composite scores.

## Customize (all in `config.py`)

- **UNIVERSE** — swap in any tickers. Saudi stocks work with the `.SR` suffix (e.g. `2222.SR` = Aramco, `1120.SR` = Al Rajhi Bank).
- **FACTOR_WEIGHTS** — your investment philosophy in four numbers. Value shop? Bump `value` to 0.4. GARP? Raise `growth` and `quality`.
- **FILTERS** — market cap floor, leverage ceiling, positive-FCF requirement.
- **METRICS** — add/remove metrics inside each factor or change intra-factor weights.

## Design decisions (interview talking points)

- **Percentile ranks, not z-scores or raw values**: robust to outliers (one 900x P/E doesn't wreck the distribution) and makes cross-metric weighting meaningful. Real quant screens do this.
- **Missing data gets a neutral 50 rank**, and any name missing half its metrics gets flagged — better than silently dropping or silently rewarding data gaps.
- **Factor scores are kept visible in the output**, not just the composite — because the *disagreement* between factors is where ideas live (e.g. high quality + high value + low momentum = potential contrarian entry).
- **Caching layer** so iterating on weights doesn't hammer the data source.

## Known limitations (know these cold for interviews)

- Yahoo Finance data quality is retail-grade: fields are sometimes missing or stale. A fund would use FactSet/Bloomberg/Capital IQ.
- Percentile ranks are relative to *your universe* — a screen over 38 mega-caps says "best of these 38," not "cheap in absolute terms."
- No sector-neutralization yet: banks always look "cheap" on P/E vs. software. (Good v2 feature: rank within sector.)
- Momentum uses simple trailing returns; funds typically use 12-1 momentum (12-month return skipping the most recent month).

## Ideas for v2

- Sector-relative ranking
- 12-1 momentum, earnings-revision factor
- Backtest module: did last year's top decile outperform?
- Pipe the top 10 straight into the tear-sheet generator (Tool 2)
