"""
SEC Filings Analyzer
Usage:
    python3 filings.py ADBE                       # red-flag scan, latest 10-K
    python3 filings.py ADBE --form 10-Q           # latest 10-Q instead
    python3 filings.py ADBE --diff                # diff risk factors, 2 latest 10-Ks
    python3 filings.py ADBE --list                # just list recent filings

Output: TICKER_FORM_analysis.md  or  TICKER_FORM_riskdiff.md
Note: EDGAR covers US-listed companies only (Tadawul names won't work here).
"""

import argparse

from edgar_client import list_filings, download_filing
from extract import html_to_text, extract_risk_factors, extract_mdna, truncate_for_llm
from analysis import red_flag_scan, risk_diff


def load_sections(filing, form):
    print(f"  downloading {form} filed {filing['date']} ...")
    text = html_to_text(download_filing(filing))
    risks = extract_risk_factors(text)
    mdna = extract_mdna(text, form)
    print(f"    risk factors: {len(risks):,} chars | MD&A: {len(mdna):,} chars")
    if not risks:
        print("    ! couldn't isolate Risk Factors — parser may need tuning for this filer")
    return risks, mdna


def main():
    p = argparse.ArgumentParser()
    p.add_argument("ticker")
    p.add_argument("--form", default="10-K", choices=["10-K", "10-Q"])
    p.add_argument("--diff", action="store_true",
                   help="compare risk factors across the 2 most recent filings")
    p.add_argument("--list", action="store_true", help="list recent filings and exit")
    args = p.parse_args()
    ticker = args.ticker.upper()

    filings = list_filings(ticker, form=args.form, count=4)
    if not filings:
        print(f"No {args.form} filings found for {ticker}.")
        return

    if args.list:
        for f in filings:
            print(f"  {f['form']}  filed {f['date']}")
        return

    if args.diff:
        if len(filings) < 2:
            print("Need at least 2 filings to diff.")
            return
        new, old = filings[0], filings[1]
        new_risks, _ = load_sections(new, args.form)
        old_risks, _ = load_sections(old, args.form)
        if not new_risks or not old_risks:
            print("Could not extract risk factors from both filings; aborting.")
            return
        print("  running AI diff ...")
        result = risk_diff(ticker, args.form, old["date"], new["date"],
                           truncate_for_llm(old_risks, 40000),
                           truncate_for_llm(new_risks, 40000))
        out = f"{ticker}_{args.form}_riskdiff.md"
        header = (f"# {ticker} — Risk Factor Diff ({args.form})\n"
                  f"*{old['date']}  →  {new['date']}*\n\n")
    else:
        filing = filings[0]
        risks, mdna = load_sections(filing, args.form)
        sections = truncate_for_llm(
            f"RISK FACTORS:\n{risks}\n\nMD&A:\n{mdna}", 80000)
        print("  running AI red-flag scan ...")
        result = red_flag_scan(ticker, args.form, filing["date"], sections)
        out = f"{ticker}_{args.form}_analysis.md"
        header = (f"# {ticker} — Filing Analysis ({args.form} filed "
                  f"{filing['date']})\n\n*AI-generated from the filing text. "
                  f"Verify quotes against the source before acting.*\n\n")

    if result is None:
        print("No AI output produced (missing key or API error). "
              "Raw filing text is cached in ./cache/ for manual reading.")
        return

    with open(out, "w") as f:
        f.write(header + result)
    print(f"\nSaved -> {out}")


if __name__ == "__main__":
    main()
