"""
Section extractor.
Converts filing HTML to plain text and slices out the sections that
matter most to analysts:
  - Item 1A  Risk Factors
  - Item 7   MD&A (10-K)  /  Item 2  MD&A (10-Q)

SEC filings are messy HTML with no standard structure, so this uses
text-pattern matching on the item headers. It works on the vast
majority of large-cap filings; when it fails it returns '' and the
tool tells you rather than silently analyzing the wrong text.
"""

import re

from lxml import html as lhtml


def html_to_text(raw_html: str) -> str:
    tree = lhtml.fromstring(raw_html.encode("utf-8"))
    for bad in tree.xpath("//script | //style"):
        bad.getparent().remove(bad)
    text = tree.text_content()
    text = text.replace("\xa0", " ")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n\s*\n+", "\n\n", text)
    return text


def _find_section(text: str, start_patterns: list[str],
                  end_patterns: list[str]) -> str:
    """
    Find the LAST occurrence of a start pattern (skips the table of
    contents, which mentions items early in the doc) and slice until
    the first end pattern after it.
    """
    starts = []
    for pat in start_patterns:
        starts += [m.start() for m in re.finditer(pat, text, re.IGNORECASE)]
    if not starts:
        return ""
    # Heuristic: ToC hits come first; the real section is a later hit
    # followed by a lot of text. Take the last start that has >2000
    # chars before the next end-marker.
    for s in sorted(starts, reverse=True):
        rest = text[s:]
        end = len(rest)
        for pat in end_patterns:
            m = re.search(pat, rest[500:], re.IGNORECASE)  # skip own header
            if m:
                end = min(end, m.start() + 500)
        if end > 2000:
            return rest[:end].strip()
    return ""


def extract_risk_factors(text: str) -> str:
    return _find_section(
        text,
        start_patterns=[r"item\s*1a[\.\:\s]+risk\s+factors"],
        end_patterns=[r"item\s*1b[\.\:\s]", r"item\s*2[\.\:\s]+propert",
                      r"unresolved\s+staff\s+comments"],
    )


def extract_mdna(text: str, form: str = "10-K") -> str:
    if form == "10-K":
        return _find_section(
            text,
            start_patterns=[r"item\s*7[\.\:\s]+management.?s\s+discussion"],
            end_patterns=[r"item\s*7a[\.\:\s]", r"item\s*8[\.\:\s]+financial"],
        )
    return _find_section(  # 10-Q
        text,
        start_patterns=[r"item\s*2[\.\:\s]+management.?s\s+discussion"],
        end_patterns=[r"item\s*3[\.\:\s]+quantitative", r"item\s*4[\.\:\s]+controls"],
    )


def truncate_for_llm(text: str, max_chars: int = 60000) -> str:
    """Keep sections within a sane prompt size."""
    if len(text) <= max_chars:
        return text
    half = max_chars // 2
    return text[:half] + "\n\n[... middle truncated ...]\n\n" + text[-half:]
