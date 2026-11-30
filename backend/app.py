"""FastAPI backend for the Bull vs. Bear AI Debate.

Endpoints:
  GET  /health                  — liveness + active LLM provider
  GET  /api/company/{ticker}    — real SEC filings, excerpts, price history
  POST /api/debate              — full debate (bull, bear, judge) on live data
"""
import sys
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

sys.path.insert(0, str(Path(__file__).parent))

from debate import run_debate  # noqa: E402
from edgar import get_filing_excerpts  # noqa: E402
from llm import ProviderUnavailable, provider_name  # noqa: E402
from market import get_price_history  # noqa: E402

app = FastAPI(title="Bull vs Bear AI Debate")
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5173"],
                   allow_methods=["*"], allow_headers=["*"])


class DebateRequest(BaseModel):
    ticker: str = Field(min_length=1, max_length=5, pattern=r"^[A-Za-z]{1,5}$")


@app.get("/health")
def health():
    return {"status": "ok", "llm_provider": provider_name()}


@app.get("/api/company/{ticker}")
def company(ticker: str):
    try:
        data = get_filing_excerpts(ticker)
        prices = get_price_history(ticker)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e)) from e
    return {**data, "price_history": prices}


@app.post("/api/debate")
def debate(req: DebateRequest):
    try:
        data = get_filing_excerpts(req.ticker)
        prices = get_price_history(req.ticker)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e)) from e
    try:
        result = run_debate(req.ticker.upper(), data["company"], data["excerpts"])
    except ProviderUnavailable as e:
        raise HTTPException(status_code=503, detail=str(e)) from e
    except ValueError as e:
        raise HTTPException(status_code=502, detail=f"judge output invalid: {e}") from e
    return {**result, "cik": data["cik"], "excerpts": data["excerpts"], "filings": data["filings"],
            "price_history": prices, "llm_provider": provider_name()}
