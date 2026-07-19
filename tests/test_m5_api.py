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


def test_query_endpoint_plans_and_searches():
    client = TestClient(app)
    try:
        app.dependency_overrides[get_client] = lambda: FakeClient([{"geo": "DACH"}])
        res = client.post("/api/query", json={"q": "founders in DACH"}).json()
        assert res["constraints"]["geo"] == "DACH"
        assert "matches" in res and "relaxed_constraints" in res
    finally:
        app.dependency_overrides.clear()


def test_channel_yield_endpoint():
    assert "channels" in TestClient(app).get("/api/channels/yield").json()
