"""
Portfolio Monitor — your morning brief.
Run:  python3 monitor.py
Output: morning_brief.md  (+ terminal summary)

Optional AI triage layer reads everything and tells you what actually
deserves attention today (needs ANTHROPIC_API_KEY in .env, same as before).
"""

import os
from datetime import date

from watchlist import WATCHLIST, OUTPUT_FILE
from collectors import (load_state, save_state, get_price_snapshot,
                        get_new_filings, get_news)

MODEL = "claude-sonnet-4-6"

TRIAGE_PROMPT = """You are the morning-meeting analyst at a fundamental fund.
Below is today's monitoring data for our watchlist: each name's thesis,
price action, new SEC filings, and headlines.

Write a brief with these sections:

## Needs Attention Today
Names where something happened that could bear on the thesis (big move,
8-K, thesis-relevant headline). For each: one tight paragraph — what
happened, and does it support or challenge the written thesis. If a new
8-K appeared, flag it first; 8-Ks are material by definition.

## No Action Needed
One line each for the rest. Resist inventing drama; "nothing thesis-
relevant" is a perfectly good answer.

## Discipline Check
If any price move might tempt an emotional decision (panic sell on a dip,
FOMO buy on a spike), say so and restate what the written thesis actually
requires.

Be terse. This is read before coffee.

=== MONITORING DATA ===
{data}
"""


def _load_key():
    key = os.environ.get("ANTHROPIC_API_KEY")
    if key:
        return key
    if os.path.exists(".env"):
        for line in open(".env"):
            if line.strip().startswith("ANTHROPIC_API_KEY"):
                return line.split("=", 1)[1].strip().strip('"').strip("'")
    return None


def ai_triage(data_text: str) -> str | None:
    key = _load_key()
    if not key:
        return None
    try:
        import anthropic
        client = anthropic.Anthropic(api_key=key)
        msg = client.messages.create(
            model=MODEL, max_tokens=1500,
            messages=[{"role": "user",
                       "content": TRIAGE_PROMPT.format(data=data_text)}])
        return "".join(b.text for b in msg.content if b.type == "text")
    except Exception as e:
        print(f"  (AI triage failed: {e})")
        return None


def main():
    state = load_state()
    today = date.today().isoformat()
    md = [f"# Morning Brief — {today}", ""]
    data_for_ai = []
    alerts = []

    for tk, cfg in WATCHLIST.items():
        print(f"checking {tk} ...")
        snap = get_price_snapshot(tk)
        filings = get_new_filings(tk, state)
        news = get_news(tk)

        # price alert?
        flag = ""
        if "chg_1d" in snap:
            if snap["chg_1d"] <= cfg["alert_drop"]:
                flag = f"🔻 DOWN {snap['chg_1d']}% — check thesis, don't panic"
                alerts.append(f"{tk} {snap['chg_1d']}%")
            elif snap["chg_1d"] >= cfg["alert_gain"]:
                flag = f"🔺 UP {snap['chg_1d']}% — check why, don't chase"
                alerts.append(f"{tk} +{snap['chg_1d']}%")
        if filings:
            alerts.append(f"{tk}: {len(filings)} new filing(s)")

        md += [f"## {tk}  —  {snap.get('price', 'n/a')}"
               + (f"  ({flag})" if flag else ""),
               f"*Thesis: {cfg['thesis']}*", ""]
        if cfg.get("entry"):
            pnl = (snap["price"] / cfg["entry"] - 1) * 100
            md += [f"Position: entry {cfg['entry']} → **{pnl:+.1f}%**", ""]
        if "chg_1d" in snap:
            md += [f"- 1d {snap['chg_1d']:+.2f}% | 5d {snap['chg_5d']:+.2f}% | "
                   f"{snap['off_high_3m']:+.1f}% off 3m high | "
                   f"volume {snap['vol_vs_avg']}x avg"]
        if filings:
            md += ["- **New filings:**"]
            for f in filings:
                items = f" (items: {f['items']})" if f.get("items") else ""
                md += [f"  - {f['form']} filed {f['date']}{items} — [link]({f['url']})"]
                state["seen_filings"].append(f["accession"])
        if news:
            md += ["- Headlines:"]
            md += [f"  - {n['title']} *({n['publisher']})*" for n in news]
        md += [""]

        data_for_ai.append(
            f"{tk} | thesis: {cfg['thesis']} | entry: {cfg.get('entry')}\n"
            f"  prices: {snap}\n  new filings: "
            f"{[(f['form'], f['date'], f.get('items')) for f in filings] or 'none'}\n"
            f"  headlines: {[n['title'] for n in news] or 'none'}")

    print("  running AI triage ...")
    triage = ai_triage("\n\n".join(data_for_ai))
    if triage:
        md = ([f"# Morning Brief — {today}", "", "# Triage", "", triage,
               "", "---", ""] + md[2:])

    with open(OUTPUT_FILE, "w") as f:
        f.write("\n".join(md))
    save_state(state)

    print(f"\nSaved -> {OUTPUT_FILE}")
    print("Alerts: " + ("; ".join(alerts) if alerts else "none — quiet day"))


if __name__ == "__main__":
    main()
