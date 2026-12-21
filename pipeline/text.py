"""Business-description text from annual reports (10-K Item 1, 20-F Item 4), for peer similarity (D-018)."""
import html as H
import re

import pandas as pd

from . import sec

INLINE = r"</?(?:span|font|b|i|u|a|em|strong|sup|sub|ix:[a-z]+)\b[^>]*>"
SEP = r"[\s\.\-–—:]*"
MAX_WORDS = 15_000  # long foreign Item 4s are mostly regulation; the business overview comes first
SECTIONS = {
    # start: "Item 1" not followed by a digit or letter (excludes 1A, 1B, 10–16); end: "Item 1A"
    "10-K": (rf"\bitem{SEP}1(?![0-9a-z]){SEP}", rf"\bitem{SEP}1a{SEP}risk\s*factors"),
    "20-F": (rf"\bitem{SEP}4(?![0-9a-z]){SEP}", rf"\bitem{SEP}(?:4a{SEP}unresolved|5{SEP}operating)"),
    "40-F": (None, None),
}


def plain(html: str) -> str:
    t = re.sub(INLINE, "", html, flags=re.I)          # inline tags: no space (fixes "B usiness")
    t = re.sub(r"<[^>]+>", " ", t)                    # block tags: space
    t = H.unescape(t).replace("\xa0", " ")
    return re.sub(r"\s+", " ", t)


def _is_reference(text: str, start: int, end: int) -> bool:
    """A cross-reference ('see Item 4. "Information on the Company—B. ..."') rather than a heading."""
    before = text[max(0, start - 3):start]
    after = text[end:end + 45]
    return bool(re.search(r"[“\"‘(,]\s*$", before) or re.search(r"^[A-Za-z ,&]{0,40}(?:[—–]\s*(?:\d\.)?[A-Z]\.|[”\"]\s*(?:of|in|and|for|,|\.))", after)
                or re.search(r"\b(?:see|in|under|and|to)\s*$", text[max(0, start - 9):start], re.I))


def business_section(html: str, form: str) -> str:
    """Longest heading-to-heading span (skips the table of contents and cross-references)."""
    text = plain(html)
    start_p, end_p = SECTIONS.get(form, (None, None))
    if not start_p:
        return ""
    starts = [m.end() for m in re.finditer(start_p, text, re.I) if not _is_reference(text, m.start(), m.end())]
    ends = [m.start() for m in re.finditer(end_p, text, re.I) if not _is_reference(text, m.start(), m.end())]
    best = ""
    for s in starts:
        e = next((e for e in ends if e > s), None)
        if e and len(best) < e - s < 600_000:
            best = text[s:e]
    return " ".join(best.split()[:MAX_WORDS])


def latest_annual_doc(cik: int, form: str) -> str:
    rec = pd.DataFrame((sec.submissions(cik) or {}).get("filings", {}).get("recent", {}))
    if rec.empty:
        return ""
    k = rec[rec.form == form]
    if k.empty:
        return ""
    k = k.iloc[0]
    url = f"https://www.sec.gov/Archives/edgar/data/{cik}/{k.accessionNumber.replace('-', '')}/{k.primaryDocument}"
    return sec.fetch(url, f"doc_{cik}_{k.accessionNumber}", max_age_hours=24 * 365, as_json=False) or ""
