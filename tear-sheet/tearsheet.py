"""
AI Tear Sheet Generator
Usage:
    python3 tearsheet.py ADBE
    python3 tearsheet.py ADBE --peers CRM,MSFT,ORCL,NOW

Output: TICKER_tearsheet.md  (open in any markdown viewer, VS Code, or Obsidian)
"""

import argparse
import sys

import pandas as pd

from data_layer import get_profile, get_financial_trends, get_peer_multiples
from analysis import generate_analysis

# Default peer groups so the tool works out of the box.
# Add your own, or pass --peers on the command line.
DEFAULT_PEERS = {
    "ADBE": ["CRM", "MSFT", "ORCL", "INTU"],
    "NVDA": ["AMD", "AVGO", "INTC", "QCOM"],
    "AAPL": ["MSFT", "GOOGL", "SSNLF"],
    "JPM": ["BAC", "GS", "MS", "WFC"],
    "XOM": ["CVX", "COP", "SHEL", "BP"],
}


def fmt_bn(x):
    return f"${x/1e9:,.1f}bn" if x else "n/a"

def fmt_pct(x):
    return f"{x:.1%}" if x is not None and not pd.isna(x) else "n/a"

def fmt_x(x):
    return f"{x:.1f}x" if x is not None and not pd.isna(x) else "n/a"


def build_data_summary(profile, trends, peers) -> str:
    """Plain-text data pack for both the markdown file and the LLM."""
    lines = [
        f"Company: {profile['name']} ({profile['ticker']}) | {profile['sector']} / {profile['industry']}",
        f"Market cap: {fmt_bn(profile['market_cap'])} | Price: {profile['price']} "
        f"(52w range {profile['52w_low']}-{profile['52w_high']})",
        f"Valuation: P/E fwd {fmt_x(profile['pe_forward'])}, EV/EBITDA {fmt_x(profile['ev_ebitda'])}, "
        f"P/S {fmt_x(profile['ps'])}",
        f"ROE: {fmt_pct(profile['roe'])} | FCF: {fmt_bn(profile['fcf'])} | "
        f"Analyst consensus: {profile['recommendation']} (target {profile['analyst_target']})",
        "",
        "Annual financials:",
        trends.to_string(float_format=lambda v: f"{v:,.0f}") if not trends.empty else "n/a",
        "",
        "Peer comparison:",
        peers.to_string() if not peers.empty else "n/a",
    ]
    return "\n".join(lines)


def render_markdown(profile, trends, peers, ai_section) -> str:
    md = [f"# {profile['name']} ({profile['ticker']}) — Tear Sheet",
          f"*{profile['sector']} · {profile['industry']}*",
          "",
          "## Snapshot",
          f"| | |",
          f"|---|---|",
          f"| Market cap | {fmt_bn(profile['market_cap'])} |",
          f"| Price | {profile['price']} (52w: {profile['52w_low']} – {profile['52w_high']}) |",
          f"| P/E (fwd) | {fmt_x(profile['pe_forward'])} |",
          f"| EV/EBITDA | {fmt_x(profile['ev_ebitda'])} |",
          f"| P/S | {fmt_x(profile['ps'])} |",
          f"| ROE | {fmt_pct(profile['roe'])} |",
          f"| Free cash flow | {fmt_bn(profile['fcf'])} |",
          f"| Dividend yield | {fmt_pct(profile['dividend_yield'])} |",
          f"| Analyst consensus | {profile['recommendation']} · target {profile['analyst_target']} |",
          "",
          "## Business",
          profile["description"],
          ""]

    if not trends.empty:
        md += ["## Financial Trends (annual)", ""]
        view = pd.DataFrame({
            "Revenue ($bn)": (trends["revenue"] / 1e9).round(1),
            "Rev growth": trends["rev_growth"].map(fmt_pct),
            "Gross margin": trends["gross_margin"].map(fmt_pct),
            "Op margin": trends["op_margin"].map(fmt_pct),
            "Net margin": trends["net_margin"].map(fmt_pct),
        })
        md += [view.to_markdown(), ""]

    if not peers.empty:
        md += ["## Valuation vs Peers", "", peers.to_markdown(), ""]

    if ai_section:
        md += ["---", "", "# Analyst View (AI-generated)", "",
               "*Generated from the data above. Verify before acting.*", "",
               ai_section, ""]

    return "\n".join(md)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("ticker", help="e.g. ADBE")
    p.add_argument("--peers", help="comma-separated peer tickers, e.g. CRM,MSFT,ORCL")
    args = p.parse_args()

    ticker = args.ticker.upper()
    peers_list = (args.peers.split(",") if args.peers
                  else DEFAULT_PEERS.get(ticker, []))

    print(f"Building tear sheet for {ticker} ...")
    profile = get_profile(ticker)
    print("  profile ✓")
    trends = get_financial_trends(ticker)
    print("  financial trends ✓")
    peers = get_peer_multiples([ticker] + peers_list) if peers_list else pd.DataFrame()
    print(f"  peers ({', '.join(peers_list) or 'none — pass --peers'}) ✓")

    data_summary = build_data_summary(profile, trends, peers)
    print("  running AI analysis ...")
    ai_section = generate_analysis(data_summary)

    out = f"{ticker}_tearsheet.md"
    with open(out, "w") as f:
        f.write(render_markdown(profile, trends, peers, ai_section))
    print(f"\nSaved -> {out}")


if __name__ == "__main__":
    main()
