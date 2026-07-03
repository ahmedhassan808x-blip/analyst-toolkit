"""
LLM analysis layer for filings.
Two modes:
  1. Red-flag scan of a single filing (Risk Factors + MD&A)
  2. Diff of Risk Factors between two filings (what changed and why it matters)

Requires ANTHROPIC_API_KEY (env var or .env file, same as the tear sheet tool).
"""

import os

MODEL = "claude-sonnet-4-6"

RED_FLAG_PROMPT = """You are a forensic-minded equity analyst with an audit background.
Below are the Risk Factors and MD&A sections from {company}'s {form} filed {date}.

Produce a markdown report with exactly these sections:

## Executive Summary
3 sentences: the overall picture management is painting, and whether the
tone is confident, cautious, or deteriorating.

## Red Flags
The 3-6 most concerning specific items. For each: what the filing says
(brief), and why an analyst should care. Prioritize: going-concern-adjacent
language, customer concentration, covenant/liquidity pressure, litigation,
related-party items, accounting changes, guidance softening.

## Notable Positives
2-3 genuinely positive signals (not marketing fluff — things like debt
paydown, margin drivers, segment acceleration).

## What Changed vs. Boilerplate
Risk factor sections are mostly boilerplate. Identify 2-3 risks that read
as SPECIFIC to this company right now rather than generic legal cover.

Quote sparingly (a few words at a time). Be direct. If the filing is
genuinely clean, say so — do not invent concerns.

=== FILING SECTIONS ===
{sections}
"""

DIFF_PROMPT = """You are an equity analyst comparing risk disclosures across two filings
from {company}: an OLDER {form} filed {old_date} and a NEWER {form} filed {new_date}.

Companies quietly add, remove, and reword risk factors — and those edits are
signals. Compare the two Risk Factors sections and produce:

## New Risks Added
Risks in the newer filing that were absent before. For each: why management
likely added it now.

## Risks Removed or Softened
Risks that disappeared or were toned down. (Removal can be bullish — or can
mean the risk already materialized.)

## Meaningful Rewording
Places where the same risk got longer, more specific, or more urgent.
Longer + more specific = the lawyers got involved = pay attention.

## Signal Assessment
2-3 sentences: net-net, is the risk disclosure trajectory improving,
stable, or deteriorating?

If the sections are substantially identical, say so plainly.

=== OLDER FILING RISK FACTORS ===
{old_risks}

=== NEWER FILING RISK FACTORS ===
{new_risks}
"""


def _load_key() -> str | None:
    key = os.environ.get("ANTHROPIC_API_KEY")
    if key:
        return key
    if os.path.exists(".env"):
        for line in open(".env"):
            if line.strip().startswith("ANTHROPIC_API_KEY"):
                return line.split("=", 1)[1].strip().strip('"').strip("'")
    return None


def _call(prompt: str) -> str | None:
    key = _load_key()
    if not key:
        print("  (no ANTHROPIC_API_KEY — skipping AI analysis)")
        return None
    try:
        import anthropic
        client = anthropic.Anthropic(api_key=key)
        msg = client.messages.create(
            model=MODEL, max_tokens=4000,
            messages=[{"role": "user", "content": prompt}],
        )
        return "".join(b.text for b in msg.content if b.type == "text")
    except Exception as e:
        print(f"  (AI analysis failed: {e})")
        return None


def red_flag_scan(company, form, date, sections) -> str | None:
    return _call(RED_FLAG_PROMPT.format(
        company=company, form=form, date=date, sections=sections))


def risk_diff(company, form, old_date, new_date, old_risks, new_risks) -> str | None:
    return _call(DIFF_PROMPT.format(
        company=company, form=form, old_date=old_date, new_date=new_date,
        old_risks=old_risks, new_risks=new_risks))
