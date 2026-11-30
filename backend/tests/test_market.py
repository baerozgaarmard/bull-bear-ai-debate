"""Tests for market.py: yfinance handling and the Stooq fallback."""
import pandas as pd
import pytest

import market


def _fake_history():
    idx = pd.to_datetime(["2026-11-25", "2026-11-26", "2026-11-27"])
    return pd.DataFrame({"Close": [350.0, 355.5, 358.2]}, index=idx)


class _FakeTicker:
    def __init__(self, frame=None, exc=None):
        self._frame, self._exc = frame, exc

    def history(self, **kwargs):
        if self._exc:
            raise self._exc
        return self._frame


def test_from_yfinance_returns_date_close_points(monkeypatch):
    monkeypatch.setattr(market.yf, "Ticker", lambda t: _FakeTicker(_fake_history()))
    pts = market._from_yfinance("AAPL")
    assert pts == [
        {"date": "2026-11-25", "close": 350.0},
        {"date": "2026-11-26", "close": 355.5},
        {"date": "2026-11-27", "close": 358.2},
    ]


def test_from_yfinance_empty_history_raises(monkeypatch):
    monkeypatch.setattr(market.yf, "Ticker", lambda t: _FakeTicker(pd.DataFrame()))
    with pytest.raises(ValueError, match="no history"):
        market._from_yfinance("AAPL")


def test_get_price_history_falls_back_to_stooq(monkeypatch):
    monkeypatch.setattr(market.yf, "Ticker",
                        lambda t: _FakeTicker(exc=RuntimeError("yahoo down")))
    monkeypatch.setattr(market, "_from_stooq",
                        lambda t: [{"date": "2026-11-27", "close": 358.2}])
    out = market.get_price_history("AAPL")
    assert out["source"] == "stooq"
    assert out["points"][0]["close"] == 358.2


def test_get_price_history_raises_when_both_sources_fail(monkeypatch):
    monkeypatch.setattr(market.yf, "Ticker",
                        lambda t: _FakeTicker(exc=RuntimeError("yahoo down")))
    monkeypatch.setattr(market, "_from_stooq",
                        lambda t: (_ for _ in ()).throw(ValueError("stooq down")))
    with pytest.raises(ValueError, match="price history unavailable"):
        market.get_price_history("AAPL")
