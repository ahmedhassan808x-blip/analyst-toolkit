"""
Scoring engine.
Converts raw metrics into percentile ranks (0-100) within the universe,
combines them into factor scores, then into a weighted composite.

Why percentile ranks instead of raw values?
  - Robust to outliers (one crazy P/E doesn't distort everything)
  - Puts all metrics on the same 0-100 scale so weights are meaningful
  - This is how real multi-factor quant screens are typically built.
"""

import pandas as pd

from config import FACTOR_WEIGHTS, METRICS, FILTERS


def apply_filters(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    dropped = []

    if FILTERS.get("min_market_cap"):
        mask = out["market_cap"].fillna(0) >= FILTERS["min_market_cap"]
        dropped += list(out.index[~mask])
        out = out[mask]

    if FILTERS.get("max_debt_to_equity") is not None:
        mask = out["debt_to_equity"].fillna(0) <= FILTERS["max_debt_to_equity"]
        dropped += list(out.index[~mask])
        out = out[mask]

    if FILTERS.get("require_positive_fcf"):
        mask = out["fcf_yield"].fillna(-1) > 0
        dropped += list(out.index[~mask])
        out = out[mask]

    if dropped:
        print(f"Filtered out {len(dropped)} names: {', '.join(dropped)}")
    return out


def _percentile_rank(series: pd.Series, higher_is_better: bool) -> pd.Series:
    """Rank a metric 0-100 within the universe. NaNs get the neutral 50."""
    s = series if higher_is_better else -series
    ranks = s.rank(pct=True) * 100
    return ranks.fillna(50.0)


def score_universe(df: pd.DataFrame) -> pd.DataFrame:
    """Add per-metric ranks, factor scores, composite score, and rank."""
    out = df.copy()

    for factor, metrics in METRICS.items():
        factor_score = pd.Series(0.0, index=out.index)
        for metric, spec in metrics.items():
            rank_col = f"rank_{metric}"
            out[rank_col] = _percentile_rank(out[metric], spec["higher_is_better"])
            factor_score += out[rank_col] * spec["weight"]
        out[f"score_{factor}"] = factor_score.round(1)

    composite = pd.Series(0.0, index=out.index)
    for factor, w in FACTOR_WEIGHTS.items():
        composite += out[f"score_{factor}"] * w
    out["composite_score"] = composite.round(1)

    out = out.sort_values("composite_score", ascending=False)
    out["rank"] = range(1, len(out) + 1)
    return out


def data_coverage_warning(df: pd.DataFrame) -> None:
    """Warn when a name is being scored mostly on neutral-50 placeholders."""
    metric_cols = [m for f in METRICS.values() for m in f]
    missing = df[metric_cols].isna().sum(axis=1)
    flagged = missing[missing >= len(metric_cols) // 2]
    for tk, n in flagged.items():
        print(f"  ! {tk}: {n}/{len(metric_cols)} metrics missing — treat its score with caution")
