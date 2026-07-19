"""M5 API: cycle-time board, channel yield, NL query, and the reasoning trace of a run."""

from fastapi.testclient import TestClient

from echo.llm.client import FakeClient
from services.api.main import app, get_client

DECK = {"claims": [{"text": "We ship weekly", "claim_type": "traction", "falsifiable": True,
                    "locator": {"slide_no": 1, "text_span": "ship"}}]}
VALIDATOR = {"contradictions": []}
FOUNDER = {"drivers": [], "risks": []}
MARKET = {"rating": "bullish", "tam_assumption_stated": True, "confidence": 0.6, "drivers": [], "risks": []}
IDEA = {"verdict": "survives", "pivot_thesis": None, "confidence": 0.6, "drivers": [], "risks": []}
MEMO = {"sections": [{"title": "S", "body": "b", "evidence_refs": [{"evidence_id": "11111111-1111-1111-1111-111111111111", "tier": "T1"}]}], "gaps": []}
ADVERSARY = {"conditions": []}
SCRIPT = [DECK, VALIDATOR, FOUNDER, MARKET, IDEA, MEMO, ADVERSARY]


def test_cycle_time_and_trace_after_apply():
    client = TestClient(app)
    try:
        app.dependency_overrides[get_client] = lambda: FakeClient(list(SCRIPT))
        oid = client.post("/api/applications", json={"company_name": "Z", "deck_text": "..."}).json()["opportunity_id"]

        board = client.get("/api/metrics/cycle_time").json()
        assert board["count"] >= 1 and board["pct_within_sla"] == 1.0  # fast pipeline is within SLA

        run_id = client.get(f"/api/opportunities/{oid}").json()["run_id"]
        trace = client.get(f"/api/runs/{run_id}/trace").json()
        # every sonnet/haiku agent in the screening chain recorded a step
        assert len(trace["steps"]) >= 5
    finally:
        app.dependency_overrides.clear()


def test_query_endpoint_aggregates_live_sources(monkeypatch):
    """Query discovers real founders across GitHub + HN + arXiv (monkeypatched — no network)."""
    from datetime import datetime, timezone

    from echo.core.enums import Tier
    from echo.watchers import arxiv_live, github_live, hn_live
    from echo.watchers.base import RawSignal

    def mk(source, handle, stype):
        sig = RawSignal(watcher_id=source, external_id=f"{source}:{handle}", kind="k",
                        actor_handle=handle, actor_name=handle, signal_type=stype, tier=Tier.T2,
                        independence_group=f"{source}:{handle}", occurred_at=datetime(2024, 1, 1, tzinfo=timezone.utc))
        prov = {handle: {"source": source, "profile_url": f"https://{source}/{handle}",
                         "item_url": f"https://{source}/{handle}/x", "item_name": "thing"}}
        return lambda q, limit=5: ([sig], prov)

    monkeypatch.setattr(github_live, "discover", mk("github", "ghdev", "repo_release_cadence"))
    monkeypatch.setattr(hn_live, "discover", mk("hackernews", "hndev", "launch"))
    monkeypatch.setattr(arxiv_live, "discover", mk("arxiv", "Ada Lovelace", "paper_first_author"))

    res = TestClient(app).post("/api/query", json={"q": "ai agents"}).json()
    assert res["live"] is True
    assert set(res["sources"]) == {"github", "hackernews", "arxiv"}
    assert len(res["matches"]) == 3


def test_channel_yield_endpoint():
    assert "channels" in TestClient(app).get("/api/channels/yield").json()
