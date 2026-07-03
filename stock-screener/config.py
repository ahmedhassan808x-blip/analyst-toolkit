"""
Configuration for the stock screener.
Edit this file to change your universe, factor weights, and filters.
"""

# ---------------------------------------------------------------------------
# UNIVERSE — the list of tickers to screen.
# Start small (30-50 names) while testing; yfinance is slow on big lists.
# Swap in your own list, an index's constituents, or Tadawul tickers
# (Saudi tickers on Yahoo use the .SR suffix, e.g. "2222.SR" for Aramco).
# ---------------------------------------------------------------------------
UNIVERSE = [
    # Mega-cap tech
    "AAPL", "MSFT", "GOOGL", "AMZN", "META", "NVDA", "AVGO", "ORCL",
    # Financials
    "JPM", "BAC", "GS", "MS", "V", "MA",
    # Healthcare
    "JNJ", "UNH", "PFE", "MRK", "ABBV", "LLY",
    # Consumer
    "PG", "KO", "PEP", "COST", "WMT", "MCD", "NKE",
    # Industrials / Energy
    "CAT", "DE", "HON", "XOM", "CVX",
    # Semis / other tech
    "AMD", "QCOM", "TXN", "ADBE", "CRM", "INTC",
]

# ---------------------------------------------------------------------------
# FACTOR WEIGHTS — must sum to 1.0
# This is your "investment philosophy" in four numbers.
# A value-tilted fund might use VALUE=0.4; a growth shop GROWTH=0.4.
# ---------------------------------------------------------------------------
FACTOR_WEIGHTS = {
    "value": 0.50,
    "quality": 0.30,
    "growth": 0.10,
    "momentum": 0.10,
}

# ---------------------------------------------------------------------------
# METRIC WEIGHTS within each factor (each block sums to 1.0)
# higher_is_better=False metrics are inverted before ranking.
# ---------------------------------------------------------------------------
METRICS = {
    "value": {
        "fcf_yield":      {"weight": 0.40, "higher_is_better": True},
        "earnings_yield": {"weight": 0.30, "higher_is_better": True},
        "ev_to_ebitda":   {"weight": 0.30, "higher_is_better": False},
    },
    "quality": {
        "roe":            {"weight": 0.35, "higher_is_better": True},
        "operating_margin": {"weight": 0.35, "higher_is_better": True},
        "debt_to_equity": {"weight": 0.30, "higher_is_better": False},
    },
    "growth": {
        "revenue_growth":  {"weight": 0.50, "higher_is_better": True},
        "earnings_growth": {"weight": 0.50, "higher_is_better": True},
    },
    "momentum": {
        "return_6m": {"weight": 0.60, "higher_is_better": True},
        "return_3m": {"weight": 0.40, "higher_is_better": True},
    },
}

# ---------------------------------------------------------------------------
# HARD FILTERS — names failing these are excluded before ranking.
# Set a value to None to disable that filter.
# ---------------------------------------------------------------------------
FILTERS = {
    "min_market_cap": 2_000_000_000,   # exclude micro/small caps (USD)
    "max_debt_to_equity": None,        # e.g. 3.0 to exclude heavy leverage
    "require_positive_fcf": False,     # True = exclude cash burners
}

# Output file
OUTPUT_FILE = "screener_output.xlsx"

