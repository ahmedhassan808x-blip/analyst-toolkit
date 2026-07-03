# SEC Filings Analyzer

Pulls 10-K / 10-Q filings straight from SEC EDGAR (free, official), extracts the two highest-signal sections — **Risk Factors** and **MD&A** — and runs AI analysis in two modes:

1. **Red-flag scan** — a forensic read of the latest filing: red flags, notable positives, and which risks are company-specific vs. legal boilerplate.
2. **Risk-factor diff** — compares Risk Factors across the two most recent filings to catch what management quietly *added, removed, or reworded*. Disclosure edits are signals: new specific language means the lawyers got involved.

## Setup

```bash
pip3 install requests lxml anthropic
```

1. **Edit `edgar_client.py`** — the `USER_AGENT` line must contain your real name and email. The SEC requires this to use their API (fair-access policy). Already pre-filled with yours.
2. Same `.env` file with `ANTHROPIC_API_KEY=...` as the tear sheet tool (copy it over).

## Run

```bash
python3 filings.py ADBE                 # red-flag scan of latest 10-K
python3 filings.py ADBE --form 10-Q     # latest quarterly instead
python3 filings.py ADBE --diff          # what changed between the last two 10-Ks
python3 filings.py ADBE --list          # list recent filings
```

Output: markdown reports (`ADBE_10-K_analysis.md`, `ADBE_10-K_riskdiff.md`).

US-listed companies only — EDGAR doesn't cover Tadawul.

## Why this maps to real fund work (interview talking points)

- **Risk-factor diffing is a real institutional technique** — research shows disclosure changes predict returns because most investors don't read them. You built the poor-man's version of a product funds pay for.
- **Your audit background**: you manually reviewed 30+ statutory documents for going-concern indicators, debt waivers, and related-party transactions at LTTH. This tool runs that same checklist over US filings at scale — the prompt literally prioritizes going-concern-adjacent language, covenant pressure, and related-party items. That's a killer resume-to-project connection.
- **ToC-skipping heuristic**: filings mention "Item 1A" in the table of contents before the real section; the extractor takes the last match with substantial content after it. Knowing *why* naive parsing fails shows real engagement with messy data.
- **Honest failure mode**: if the parser can't isolate a section, it says so instead of analyzing the wrong text. Silent wrong answers are the cardinal sin of research automation.

## Known limitations

- HTML parsing is heuristic; some filers' odd formatting will defeat it (the tool tells you when it does). Foreign private issuers file 20-Fs, which use a different structure — not yet supported.
- Long sections get middle-truncated to fit the AI context; extremely long risk sections may lose some content.
- Earnings call transcripts aren't included — no reliable free source; if you later get access to one, the analysis prompts here extend naturally.

## v2 ideas

- 8-K monitoring (material events, often the first public signal)
- Quarterly MD&A tone-tracking across 4+ quarters
- Chain with the tear sheet: one command → tear sheet + filing scan per ticker
