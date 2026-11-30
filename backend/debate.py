"""Debate orchestration: Bull argues long, Bear argues short, Judge scores.

Every argument must cite the filing excerpts it uses, by [n]. The judge scores
on a published rubric (see RUBRIC) and returns JSON; if the judge's output
is not parseable JSON, the debate fails loudly instead of inventing a score.
"""
import json
import re

from llm import generate

RUBRIC = {
    "evidence_quality": "Use of concrete numbers and facts from the excerpts (0-10)",
    "filing_grounding": "Every claim traces to a cited excerpt; no invented figures (0-10)",
    "logic": "Coherence of the investment thesis; risks acknowledged, not ignored (0-10)",
}

BULL_SYSTEM = ("You are the BULL debater in a stock debate. Argue the stock is a BUY. "
               "Use ONLY the filing excerpts provided. Cite each fact as [n] using the "
               "excerpt numbers. Never invent numbers, quotes, or filing content. "
               "Keep it under 250 words.")
BEAR_SYSTEM = ("You are the BEAR debater in a stock debate. Argue the stock is a SELL or "
               "AVOID. Use ONLY the filing excerpts provided. Cite each fact as [n] using "
               "the excerpt numbers. Never invent numbers, quotes, or filing content. "
               "Keep it under 250 words.")
JUDGE_SYSTEM = ("You are the JUDGE. Score both debaters on the rubric and pick a winner. "
                "Reply with JSON ONLY, no other text: "
                '{"bull": {"evidence_quality": n, "filing_grounding": n, "logic": n}, '
                '"bear": {"evidence_quality": n, "filing_grounding": n, "logic": n}, '
                '"winner": "bull"|"bear", "reasons": "..."}')


def _excerpts_block(excerpts: list[dict]) -> str:
    return "\n\n".join(
        f"[{i + 1}] ({e['form']}, filed {e['filing_date']}) {e['text']}"
        for i, e in enumerate(excerpts))


def run_debate(ticker: str, company: str | None, excerpts: list[dict]) -> dict:
    block = _excerpts_block(excerpts)
    ctx = f"Company: {company or ticker} ({ticker}).\n\nFiling excerpts:\n{block}"

    bull = generate(
        f"{ctx}\n\nMake the bull case: why is this stock a BUY, based only on these excerpts?",
        BULL_SYSTEM)
    bear = generate(
        f"{ctx}\n\nThe bull case was:\n{bull}\n\nNow make the bear case: why is this stock a SELL or AVOID, "
        "based only on these excerpts? Address the bull's points where they are weak.",
        BEAR_SYSTEM)
    judge_raw = generate(
        f"{ctx}\n\nBULL case:\n{bull}\n\nBEAR case:\n{bear}\n\nScore both on: "
        "evidence_quality, filing_grounding, logic (each 0-10). Pick a winner.",
        JUDGE_SYSTEM)
    verdict = parse_verdict(judge_raw)
    return {
        "ticker": ticker,
        "turns": [
            {"role": "bull", "text": bull},
            {"role": "bear", "text": bear},
        ],
        "verdict": verdict,
        "rubric": RUBRIC,
    }


def parse_verdict(raw: str) -> dict:
    """Parse the judge's JSON. Tolerates prose around the JSON object."""
    m = re.search(r"\{.*\}", raw, flags=re.DOTALL)
    if not m:
        raise ValueError(f"judge returned no JSON: {raw[:200]!r}")
    data = json.loads(m.group(0))
    for side in ("bull", "bear"):
        scores = data[side]
        for key in RUBRIC:
            v = scores[key]
            if not isinstance(v, (int, float)) or not 0 <= v <= 10:
                raise ValueError(f"judge score out of range: {side}.{key}={v!r}")
    if data["winner"] not in ("bull", "bear"):
        raise ValueError(f"judge winner invalid: {data['winner']!r}")
    for side in ("bull", "bear"):
        data[side]["total"] = sum(data[side][k] for k in RUBRIC)
    return data
