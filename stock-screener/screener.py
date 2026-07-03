"""
Stock Screener + Ranking Engine
Run:  python screener.py
Output: screener_output.xlsx (ranked watchlist with factor breakdown)
"""

import pandas as pd

from config import UNIVERSE, OUTPUT_FILE, FACTOR_WEIGHTS
from data_fetcher import fetch_universe
from scoring import apply_filters, score_universe, data_coverage_warning


DISPLAY_COLS = [
    "rank", "name", "sector", "composite_score",
    "score_value", "score_quality", "score_growth", "score_momentum",
    "market_cap", "price",
    "fcf_yield", "earnings_yield", "ev_to_ebitda",
    "roe", "operating_margin", "debt_to_equity",
    "revenue_growth", "earnings_growth",
    "return_6m", "return_3m",
]

PCT_COLS = ["fcf_yield", "earnings_yield", "roe", "operating_margin",
            "revenue_growth", "earnings_growth", "return_6m", "return_3m"]


def export_excel(df: pd.DataFrame, path: str) -> None:
    view = df[DISPLAY_COLS].copy()
    view["market_cap"] = (view["market_cap"] / 1e9).round(1)  # in $bn
    view = view.rename(columns={"market_cap": "mkt_cap_$bn"})

    with pd.ExcelWriter(path, engine="openpyxl") as writer:
        view.to_excel(writer, sheet_name="Ranked Screen", index=True)
        ws = writer.sheets["Ranked Screen"]

        # Column widths
        for col_cells in ws.columns:
            width = max(len(str(c.value)) if c.value is not None else 0
                        for c in col_cells) + 2
            ws.column_dimensions[col_cells[0].column_letter].width = min(width, 28)

        # Percentage formatting
        header = [c.value for c in ws[1]]
        from openpyxl.styles import Font, PatternFill
        for name in PCT_COLS:
            if name in header:
                idx = header.index(name) + 1
                for row in ws.iter_rows(min_row=2, min_col=idx, max_col=idx):
                    row[0].number_format = "0.0%"

        # Header styling
        for cell in ws[1]:
            cell.font = Font(bold=True, color="FFFFFF")
            cell.fill = PatternFill("solid", fgColor="1F3864")

        # Color-scale on composite score
        from openpyxl.formatting.rule import ColorScaleRule
        if "composite_score" in header:
            col = ws[1][header.index("composite_score")].column_letter
            ws.conditional_formatting.add(
                f"{col}2:{col}{ws.max_row}",
                ColorScaleRule(start_type="min", start_color="F8696B",
                               mid_type="percentile", mid_value=50, mid_color="FFEB84",
                               end_type="max", end_color="63BE7B"))

    print(f"\nSaved -> {path}")


def main():
    print(f"Screening {len(UNIVERSE)} tickers "
          f"(weights: {', '.join(f'{k}={v}' for k, v in FACTOR_WEIGHTS.items())})\n")

    df = fetch_universe(UNIVERSE)
    df = apply_filters(df)
    data_coverage_warning(df)
    scored = score_universe(df)

    top = scored.head(10)[["rank", "name", "composite_score",
                           "score_value", "score_quality",
                           "score_growth", "score_momentum"]]
    print("\n=== TOP 10 ===")
    print(top.to_string())

    export_excel(scored, OUTPUT_FILE)


if __name__ == "__main__":
    main()
