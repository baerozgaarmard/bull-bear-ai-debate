"""Real market data for a ticker.

Primary source: yfinance (Yahoo Finance). Fallback: Stooq free daily CSV,
used only if yfinance fails — the source is recorded in the response so the
UI never presents fallback data as if it came from the primary source.
"""
import csv
import io

import yfinance as yf

from http_client import client as http_client

STOOQ_URL = "https://stooq.com/q/d/l/?s={symbol}.us&i=d"


def _from_yfinance(ticker: str, period: str = "6mo") -> list[dict]:
    hist = yf.Ticker(ticker).history(period=period, interval="1d")
    if hist is None or hist.empty:
        raise ValueError("yfinance returned no history")
    out = []
    for date, row in hist.iterrows():
        out.append({"date": date.strftime("%Y-%m-%d"), "close": round(float(row["Close"]), 2)})
    return out


def _from_stooq(ticker: str) -> list[dict]:
    resp = http_client(headers={"User-Agent": "bull-bear-ai-debate/1.0"}).get(
        STOOQ_URL.format(symbol=ticker.lower()))
    resp.raise_for_status()
    out = []
    for row in csv.DictReader(io.StringIO(resp.text)):
        try:
            out.append({"date": row["Date"], "close": round(float(row["Close"]), 2)})
        except (KeyError, ValueError):
            continue
    if not out:
        raise ValueError("stooq returned no rows")
    return out[-130:]  # ~6 months of trading days


def get_price_history(ticker: str) -> dict:
    """Daily closes for the last ~6 months. Returns {source, points}."""
    try:
        return {"source": "yfinance", "points": _from_yfinance(ticker)}
    except Exception as e:  # noqa: BLE001 - fallback is the point
        try:
            return {"source": "stooq", "points": _from_stooq(ticker)}
        except Exception:
            raise ValueError(f"price history unavailable for {ticker!r}: {e}") from e
