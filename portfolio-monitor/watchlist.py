"""
Your watchlist. This is the heart of the monitor.

For each position (or watch-only name), record:
  - thesis: WHY you own/watch it, written BEFORE you buy. One or two lines.
  - entry: your entry price (None if watch-only)
  - alert_drop / alert_gain: daily % move that should grab your attention

The discipline of writing the thesis here — before entry — is the entire
point. When a stock moves, the question is never "is it up or down?" but
"has anything changed about my thesis?" This file makes that comparison
automatic.
"""

WATCHLIST = {
    "ADBE": {
        "thesis": "Quality compounder priced as AI-disruption victim. 10% FCF yield, "
                  "89% gross margins. Bet: Firefly defends the moat better than feared.",
        "entry": None,          # e.g. 221.09 once you actually buy
        "alert_drop": -3.0,     # flag if down more than 3% in a day
        "alert_gain": 5.0,
    },
    "QCOM": {
        "thesis": "Balanced factor profile from screener. Cheap for its quality; "
                  "watching for datacenter/auto diversification progress.",
        "entry": None,
        "alert_drop": -3.0,
        "alert_gain": 5.0,
    },
    "NVDA": {
        "thesis": "Watch-only. Elite quality/growth, weak value. Tracking to learn "
                  "how the market treats the AI supply chain.",
        "entry": None,
        "alert_drop": -4.0,
        "alert_gain": 6.0,
    },
}

# Forms worth an immediate look. 8-K = material events (the early warning).
FILING_FORMS = ["8-K", "10-Q", "10-K"]

# Your SEC User-Agent (required by their fair-access policy)
USER_AGENT = "Ahmed Eldemerdash ahmedhassan808x@gmail.com"

OUTPUT_FILE = "morning_brief.md"
STATE_FILE = "state.json"   # remembers what you've already seen
