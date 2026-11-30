"""Tests for debate.py: judge verdict parsing and debate structure."""
import pytest

import debate

GOOD_VERDICT = (
    '{"bull": {"evidence_quality": 8, "filing_grounding": 9, "logic": 7}, '
    '"bear": {"evidence_quality": 6, "filing_grounding": 7, "logic": 8}, '
    '"winner": "bull", "reasons": "Bull cited revenue growth from the filing."}'
)

EXCERPTS = [
    {"text": "Revenue grew 12% to $100 billion.", "form": "10-K", "filing_date": "2026-11-03",
     "accession": "0000320193-26-000012"},
    {"text": "The company faces intense competition and supply chain risks.",
     "form": "10-K", "filing_date": "2026-11-03", "accession": "0000320193-26-000012"},
]


def test_parse_verdict_plain_json():
    v = debate.parse_verdict(GOOD_VERDICT)
    assert v["winner"] == "bull"
    assert v["bull"]["total"] == 24
    assert v["bear"]["total"] == 21


def test_parse_verdict_tolerates_surrounding_prose():
    v = debate.parse_verdict(f"Here is my verdict:\n{GOOD_VERDICT}\nThat is all.")
    assert v["winner"] == "bull"


def test_parse_verdict_rejects_out_of_range_score():
    bad = GOOD_VERDICT.replace('"evidence_quality": 8', '"evidence_quality": 11')
    with pytest.raises(ValueError, match="out of range"):
        debate.parse_verdict(bad)


def test_parse_verdict_rejects_no_json():
    with pytest.raises(ValueError, match="no JSON"):
        debate.parse_verdict("I refuse to score this.")


def test_run_debate_structure_with_stubbed_llm(monkeypatch):
    calls = []

    def fake_generate(prompt, system):
        calls.append(system[:12])
        if "BULL" in system:
            return "Bull case [1]: revenue grew 12%."
        if "BEAR" in system:
            return "Bear case [2]: competition is intense."
        return GOOD_VERDICT

    monkeypatch.setattr(debate, "generate", fake_generate)
    out = debate.run_debate("AAPL", "Apple Inc.", EXCERPTS)
    assert [t["role"] for t in out["turns"]] == ["bull", "bear"]
    assert "[1]" in out["turns"][0]["text"] and "[2]" in out["turns"][1]["text"]
    assert out["verdict"]["winner"] == "bull"
    assert out["rubric"]["evidence_quality"].startswith("Use of concrete")
    assert len(calls) == 3  # bull, bear, judge — exactly one call each
