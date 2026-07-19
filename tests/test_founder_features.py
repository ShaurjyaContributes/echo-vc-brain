"""Conviction score, tool layer (mock), market hook, founder memo, and outreach draft."""

from datetime import datetime, timezone

from echo.agents.outreach import draft_outreach
from echo.core.events import InMemoryEventStore, emit
from echo.core.models import FounderScore
from echo.identity.resolve import Actor, PersonIndex
from echo.llm.client import FakeClient
from echo.pipeline.founder_memo import generate_founder_memo
from echo.scoring.conviction import conviction_score
from echo.tools.composio_tools import MockTools, get_tools
from echo.tools.market import market_snapshot


def _fs(headline, conf, traj=50.0):
    return FounderScore(shipping=50, depth=50, pull=50, trajectory=traj, headline=headline,
                        interval_lo=max(0.0, headline - 10), interval_hi=min(100.0, headline + 10),
                        confidence=conf)


def test_conviction_rewards_confidence_and_momentum():
    assert conviction_score(_fs(60, 0.9)) > conviction_score(_fs(60, 0.1))  # confidence
    assert conviction_score(_fs(60, 0.5, traj=75)) > conviction_score(_fs(60, 0.5, traj=25))  # momentum
    assert 0 <= conviction_score(_fs(90, 1.0, 75)) <= 100


def test_tools_mock_is_offline_and_labeled():
    tools = get_tools()  # no COMPOSIO_API_KEY in tests
    assert isinstance(tools, MockTools)
    r = tools.send_email("f@x.com", "hi", "body")
    assert r.ok and r.live is False and "simulated" in r.data["note"]


def test_market_snapshot_deterministic_and_flagged():
    a, b = market_snapshot("devtools"), market_snapshot("devtools")
    assert a == b and a["live"] is False and a["tam_usd_b"] > 0


def test_outreach_draft_cites_the_artefact():
    d = draft_outreach(
        "Jane Real", "their repo github.com/jane",
        FakeClient([{"subject": "Your repo", "body": "Saw github.com/jane — sharp.", "cited_evidence": "github.com/jane"}]),
    )
    assert d.cited_evidence == "github.com/jane"


def test_founder_memo_from_footprint():
    store, idx = InMemoryEventStore(), PersonIndex()
    pid = idx.create_person(Actor(handle="jane", source="github", name="Jane Real"))
    emit(store, entity_type="person", entity_id=pid, event_type="evidence.observed",
         payload={"signal_type": "repo_release_cadence", "tier": "T2", "independence_group": "r"},
         source="github", occurred_at=datetime(2025, 1, 1, tzinfo=timezone.utc))

    script = [
        {"drivers": [], "risks": []},  # founder
        {"rating": "bullish", "tam_assumption_stated": True, "confidence": 0.6, "drivers": [], "risks": []},
        {"verdict": "survives", "pivot_thesis": None, "confidence": 0.6, "drivers": [], "risks": []},
        {"sections": [{"title": "Snapshot", "body": "Ships real tools.", "evidence_refs": []}],
         "gaps": ["Cap table: not disclosed"]},  # memo (guard=False keeps the section)
        {"conditions": []},  # adversary
    ]
    memo = generate_founder_memo(store, idx, pid, FakeClient(script), datetime(2026, 6, 1, tzinfo=timezone.utc))
    assert memo["decision"]["action"]
    assert memo["memo"]["sections"]  # kept despite empty evidence_refs (footprint-grounded)
    assert "Cap table: not disclosed" in memo["memo"]["gaps"]
    assert memo["market"]["live"] is False
    assert 0 <= memo["conviction"] <= 100
