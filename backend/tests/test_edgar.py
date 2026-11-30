"""Tests for edgar.py using a real AAPL submissions fixture (fetched live
from data.sec.gov on 2026-11-30, trimmed to the fields the parser reads)."""
import json
from pathlib import Path

import edgar

FIX = Path(__file__).parent / "fixtures"


class _Resp:
    def __init__(self, payload):
        self._payload = payload

    def json(self):
        return self._payload

    @property
    def text(self):
        return ""


class _FakeClient:
    def __init__(self, payload):
        self._payload = payload

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def get(self, url):
        return _Resp(self._payload)


def _fixture(name):
    return json.loads((FIX / name).read_text())


def test_strip_html_drops_ix_and_hidden_divs():
    html = ("<html><body><div style=\"display:none\">hidden taxonomy</div>"
            "<ix:header><ix:hidden>secret</ix:hidden></ix:header>"
            "<p>Visible prose.</p></body></html>")
    text = edgar.strip_html(html)
    assert "Visible prose." in text
    assert "hidden taxonomy" not in text and "secret" not in text


def test_extract_excerpts_skips_cover_page_boilerplate():
    text = ("Indicate by check mark whether the Registrant is a large accelerated filer. " * 4
            + "Revenue grew 12% as demand remained strong. " * 6)
    excerpts = edgar.extract_excerpts(text, max_excerpts=8, window=200)
    assert excerpts and all("check mark" not in e for e in excerpts)
    assert any("Revenue grew" in e for e in excerpts)


def test_extract_excerpts_skips_taxonomy_junk():
    junk = "LongTermDebt http://fasb.org/us-gaap/2026#LongTermDebtNoncurrent " * 8
    good = "Revenue grew 12% as demand for iPhone remained strong. " * 6
    excerpts = edgar.extract_excerpts(junk + good, max_excerpts=8, window=200)
    assert excerpts and all("fasb.org" not in e for e in excerpts)
    assert any("Revenue grew" in e for e in excerpts)


def test_strip_html_drops_script_table_and_keeps_text():
    html = ("<html><head><style>.x{}</style><script>var a=1;</script></head>"
            "<body><p>Revenue grew 10%.</p><table><tr><td>999</td></tr></table>"
            "<p>Risk factors follow.</p></body></html>")
    text = edgar.strip_html(html)
    assert "Revenue grew 10%" in text
    assert "Risk factors follow." in text
    assert "var a=1" not in text and "999" not in text


def test_extract_excerpts_finds_keyword_windows_and_dedupes():
    text = ("Revenue was $100 billion. " * 5 + "The company faces risk factors "
            "from competition. " * 3 + "No keyword here. " * 20)
    excerpts = edgar.extract_excerpts(text, max_excerpts=8, window=200)
    assert excerpts, "expected at least one excerpt"
    assert any("Revenue" in e for e in excerpts)
    assert any("risk factors" in e for e in excerpts)
    assert len(excerpts) == len({e[:120] for e in excerpts})


def test_get_cik_resolves_aapl_from_fixture(monkeypatch):
    monkeypatch.setattr(edgar, "_client", lambda: _FakeClient(_fixture("tickers.json")))
    edgar._tickers_cache = None
    assert edgar.get_cik("aapl") == 320193
    assert edgar.get_cik("MSFT") == 789019


def test_latest_filings_parses_real_fixture(monkeypatch):
    monkeypatch.setattr(edgar, "_client",
                        lambda: _FakeClient(_fixture("aapl_submissions.json")))
    filings = edgar.latest_filings(320193)
    assert [f["form"] for f in filings] == ["10-K", "10-Q"]
    assert filings[0]["filing_date"] == "2026-11-03"
    assert filings[0]["accession"]
    assert filings[0]["primary_doc"].endswith(".htm")


def test_get_cik_unknown_ticker_raises(monkeypatch):
    monkeypatch.setattr(edgar, "_client", lambda: _FakeClient(_fixture("tickers.json")))
    edgar._tickers_cache = None
    try:
        edgar.get_cik("ZZZZ")
    except ValueError as e:
        assert "ZZZZ" in str(e)
    else:
        raise AssertionError("expected ValueError for unknown ticker")
