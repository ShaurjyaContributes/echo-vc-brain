"""M2 LLM agents via the fake client: validator, reasoners, memo padding-guard, adversary."""

from echo.agents.axis_reasoners import reason_idea, reason_market
from echo.agents.memo import adversary, compose_memo
from echo.agents.validator import validate_internal
from echo.core.enums import Rating, Verdict
from echo.llm.client import FakeClient

_EV = {"evidence_id": "11111111-1111-1111-1111-111111111111", "tier": "T1"}


def test_validator_catches_contradiction():
    resp = {"contradictions": [{"claim_a": 0, "claim_b": 1, "rationale": "40 vs 12 customers"}]}
    report = validate_internal(["40 paying customers", "12 logos total"], FakeClient([resp]))
    assert len(report.contradictions) == 1 and report.contradictions[0].claim_a == 0


def test_validator_clean_deck_returns_empty():
    report = validate_internal(["A", "B"], FakeClient([{"contradictions": []}]))
    assert report.contradictions == []


def test_market_reasoner_returns_rating_not_number():
    r = reason_market(
        "dossier",
        FakeClient([{"rating": "bullish", "tam_assumption_stated": True, "confidence": 0.7}]),
    )
    assert r.rating == Rating.bullish


def test_idea_reasoner_pivot():
    r = reason_idea(
        "dossier",
        FakeClient([{"verdict": "pivot_viable", "pivot_thesis": "go vertical", "confidence": 0.6}]),
    )
    assert r.verdict == Verdict.pivot_viable and r.pivot_thesis == "go vertical"


def test_memo_padding_guard_drops_evidence_free_sections():
    resp = {
        "sections": [
            {"title": "Snapshot", "body": "real", "evidence_refs": [_EV]},
            {"title": "Filler", "body": "padding", "evidence_refs": []},
        ],
        "gaps": ["Cap table: not disclosed"],
    }
    memo = compose_memo("dossier", FakeClient([resp]))
    assert [s.title for s in memo.sections] == ["Snapshot"]
    assert memo.gaps == ["Cap table: not disclosed"]


def test_adversary_returns_falsifying_conditions():
    resp = {"conditions": [{"condition": "churn too high", "evidence_that_would_settle": "cohort data"}]}
    bear = adversary("memo", FakeClient([resp]))
    assert len(bear.conditions) == 1
