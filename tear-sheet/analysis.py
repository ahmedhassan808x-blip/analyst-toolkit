"""
LLM analysis layer (optional).
Sends the tear sheet's data to Claude and gets back a structured
bull case / bear case / key questions section.

Setup: get an API key at https://console.anthropic.com, then either
  export ANTHROPIC_API_KEY="sk-ant-..."      (in your terminal), or
  create a file named .env in this folder containing that same line.

If no key is found, the tear sheet is generated data-only.
"""

import os

MODEL = "claude-sonnet-4-6"

ANALYST_PROMPT = """You are an equity research analyst at a fundamental long/short fund.
Below is factual data on a company. Using ONLY this data (do not invent numbers),
write a concise analysis with exactly these sections in markdown:

## Bull Case
3-4 bullet points. Each must reference a specific number from the data.

## Bear Case
3-4 bullet points. Each must reference a specific number from the data.

## Key Questions for Further Research
3 questions a diligent analyst would need to answer before investing.
Focus on what the data CANNOT tell us (competitive dynamics, management,
durability of trends).

## One-Line Verdict
A single sentence: is this closer to a quality compounder, a value
opportunity, a value trap risk, or a momentum story — and why.

Be intellectually honest. If the data is mixed, say so. Never hedge every
statement into meaninglessness.

=== COMPANY DATA ===
{data}
"""


def _load_key() -> str | None:
    key = os.environ.get("ANTHROPIC_API_KEY")
    if key:
        return key
    if os.path.exists(".env"):
        for line in open(".env"):
            line = line.strip()
            if line.startswith("ANTHROPIC_API_KEY"):
                return line.split("=", 1)[1].strip().strip('"').strip("'")
    return None


def generate_analysis(data_summary: str) -> str | None:
    """Returns markdown analysis, or None if no API key / call fails."""
    key = _load_key()
    if not key:
        print("  (no ANTHROPIC_API_KEY found — skipping AI analysis section)")
        return None
    try:
        import anthropic
    except ImportError:
        print("  (anthropic package not installed — run: pip3 install anthropic)")
        return None
    try:
        client = anthropic.Anthropic(api_key=key)
        msg = client.messages.create(
            model=MODEL,
            max_tokens=1500,
            messages=[{
                "role": "user",
                "content": ANALYST_PROMPT.format(data=data_summary),
            }],
        )
        return "".join(b.text for b in msg.content if b.type == "text")
    except Exception as e:
        print(f"  (AI analysis failed: {e})")
        return None
