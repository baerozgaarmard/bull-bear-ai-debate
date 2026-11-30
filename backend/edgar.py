"""SEC EDGAR access: ticker -> CIK -> latest 10-K/10-Q -> cited excerpts.

All data comes from sec.gov. No filing content is invented: excerpts are
verbatim windows of the filing's own text, each labelled with its source.
"""
import re
from html.parser import HTMLParser

from http_client import client as http_client

USER_AGENT = "bull-bear-ai-debate/1.0 (research project; ayushbhatt207@gmail.com)"
TICKERS_URL = "https://www.sec.gov/files/company_tickers.json"
SUBMISSIONS_URL = "https://data.sec.gov/submissions/CIK{cik:010d}.json"
DOC_URL = "https://www.sec.gov/Archives/edgar/data/{cik}/{accession}/{doc}"

# Keywords used to find debate-relevant passages. The list is a search aid
# only; the excerpts themselves are verbatim filing text.
KEYWORDS = [
    "revenue", "net income", "gross margin", "operating margin",
    "cash flow", "debt", "risk factor", "competition", "demand",
    "growth", "decline", "guidance", "outlook", "litigation",
    "supply chain", "tariff", "impairment", "loss",
]

_tickers_cache = None


class _TextStripper(HTMLParser):
    """Minimal HTML -> text. Scripts, styles, tables, inline-XBRL tags and
    display:none blocks are dropped, not rendered."""

    SKIP_TAGS = ("script", "style", "table")
    VOID_TAGS = ("br", "hr", "img", "meta", "link", "input", "col")

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []
        self._skip_stack: list[str] = []

    def _is_hidden_div(self, attrs) -> bool:
        return any(k == "style" and "display:none" in v.replace(" ", "")
                   for k, v in attrs)

    def handle_starttag(self, tag, attrs):
        if self._skip_stack:
            # Inside a dropped block: track nesting so the block ends
            # at the right closing tag (void elements have no end tag).
            if tag not in self.VOID_TAGS:
                self._skip_stack.append(tag)
            return
        if (tag in self.SKIP_TAGS or tag.startswith("ix:")
                or (tag == "div" and self._is_hidden_div(attrs))):
            self._skip_stack.append(tag)
        elif tag in ("p", "div", "br", "tr", "h1", "h2", "h3", "li"):
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if self._skip_stack and self._skip_stack[-1] == tag:
            self._skip_stack.pop()

    def handle_data(self, data):
        if not self._skip_stack:
            self.parts.append(data)

    def text(self):
        return re.sub(r"[ \t]+", " ", "".join(self.parts))


def strip_html(html: str) -> str:
    p = _TextStripper()
    p.feed(html)
    return p.text()


def _client():
    return http_client(headers={"User-Agent": USER_AGENT}, timeout=30.0)


def get_cik(ticker: str) -> int:
    """Resolve a ticker symbol to its SEC CIK number."""
    global _tickers_cache
    if _tickers_cache is None:
        with _client() as c:
            _tickers_cache = c.get(TICKERS_URL).json()
    t = ticker.strip().upper()
    for entry in _tickers_cache.values():
        if entry["ticker"] == t:
            return int(entry["cik_str"])
    raise ValueError(f"ticker {t!r} not found in SEC company tickers")


def latest_filings(cik: int, forms=("10-K", "10-Q"), limit: int = 2) -> list[dict]:
    """Most recent 10-K/10-Q filings, newest first."""
    with _client() as c:
        data = c.get(SUBMISSIONS_URL.format(cik=cik)).json()
    recent = data["filings"]["recent"]
    out = []
    for i in range(len(recent["accessionNumber"])):
        if recent["form"][i] in forms:
            out.append({
                "accession": recent["accessionNumber"][i],
                "form": recent["form"][i],
                "filing_date": recent["filingDate"][i],
                "report_date": recent["reportDate"][i],
                "primary_doc": recent["primaryDocument"][i],
                "company": data.get("name"),
            })
        if len(out) >= limit:
            break
    return out


def fetch_filing_text(cik: int, filing: dict) -> str:
    accession = filing["accession"].replace("-", "")
    url = DOC_URL.format(cik=cik, accession=accession, doc=filing["primary_doc"])
    with _client() as c:
        resp = c.get(url)
        resp.raise_for_status()
    return strip_html(resp.text)


# Excerpts containing these are XBRL taxonomy noise, not filing prose.
JUNK_MARKERS = ("fasb.org", "us-gaap", "http://", "https://", "dei:")
# Cover-page / table-of-contents boilerplate — real text, but useless for debate.
COVER_MARKERS = ("indicate by check mark", "large accelerated filer",
                 "documents incorporated by reference", "table of contents")


def extract_excerpts(text: str, max_excerpts: int = 8, window: int = 600) -> list[str]:
    """Verbatim windows around whole-word keyword hits, de-duplicated,
    in filing order. Taxonomy noise is skipped, never shown as prose."""
    flat = re.sub(r"\s+", " ", text)
    hits = []
    for kw in KEYWORDS:
        for m in re.finditer(r"\b" + re.escape(kw) + r"\b", flat, flags=re.IGNORECASE):
            start = max(0, m.start() - window // 2)
            hits.append((start, flat[start:start + window].strip()))
    hits.sort(key=lambda h: h[0])
    out, seen = [], set()
    for _, excerpt in hits:
        key = excerpt[:120]
        if key in seen or len(excerpt) < 200:
            continue
        if any(j in excerpt.lower() for j in JUNK_MARKERS + COVER_MARKERS):
            continue
        seen.add(key)
        out.append(excerpt)
        if len(out) >= max_excerpts:
            break
    return out


def get_filing_excerpts(ticker: str) -> dict:
    """Full pipeline for one ticker: filings + cited excerpts."""
    cik = get_cik(ticker)
    filings = latest_filings(cik)
    if not filings:
        raise ValueError(f"no 10-K/10-Q filings found for {ticker!r}")
    excerpts = []
    used = []
    for f in filings:
        text = fetch_filing_text(cik, f)
        for e in extract_excerpts(text):
            excerpts.append({
                "text": e,
                "form": f["form"],
                "filing_date": f["filing_date"],
                "accession": f["accession"],
            })
        used.append(f)
        if len(excerpts) >= 8:
            break
    if not excerpts:
        raise ValueError(f"no usable excerpts extracted for {ticker!r}")
    return {"ticker": ticker.upper(), "cik": cik, "company": used[0].get("company"),
            "filings": used, "excerpts": excerpts[:8]}
