"""M2 API spine: apply runs extract -> validate -> reason -> decide -> memo -> bear.
FakeClient scripts the 7 LLM calls in order; no key/network needed."""

from fastapi.testclient import TestClient

from echo.llm.client import FakeClient
from services.api.main import app, get_client

_EV = {"evidence_id": "11111111-1111-1111-1111-111111111111", "tier": "T1"}

DECK = {
    "claims": [
        {"text": "40 paying customers", "claim_type": "traction", "falsifiable": True,
         "locator": {"slide_no": 4, "text_span": "40"}},
        {"text": "12 logos total", "claim_type": "traction", "falsifiable": True,
         "locator": {"slide_no": 9, "text_span": "12"}},
        {"text": "Best-in-class UX", "claim_type": "other", "falsifiable": False,
         "locator": {"slide_no": 2, "text_span": "best-in-class UX"}},
    ]
}
VALIDATOR = {"contradictions": [{"claim_a": 0, "claim_b": 1, "rationale": "40 customers vs 12 logos"}]}
FOUNDER = {"drivers": [], "risks": []}
MARKET = {"rating": "bear", "tam_assumption_stated": True, "confidence": 0.5, "drivers": [], "risks": []}
IDEA = {"verdict": "dead", "pivot_thesis": None, "confidence": 0.5, "drivers": [], "risks": []}
MEMO = {"sections": [{"title": "Snapshot", "body": "...", "evidence_refs": [_EV]}],
        "gaps": ["Cap table: not disclosed"]}
ADVERSARY = {"conditions": [{"condition": "churn", "evidence_that_would_settle": "cohort data"}]}

SCRIPT = [DECK, VALIDATOR, FOUNDER, MARKET, IDEA, MEMO, ADVERSARY]


def _client():
    app.dependency_overrides[get_client] = lambda: FakeClient(list(SCRIPT))
    return TestClient(app)


def test_full_pipeline_dossier():
    client = _client()
    try:
        r = client.post("/api/applications", json={"company_name": "Acme", "deck_text": "..."})
        assert r.status_code == 200
        oid = r.json()["opportunity_id"]
        d = client.get(f"/api/opportunities/{oid}").json()

        # contradiction caught -> both traction claims flagged
        assert d["claims"][0]["verification_state"] == "contradicted"
        assert d["claims"][1]["verification_state"] == "contradicted"
        assert len(d["contradictions"]) == 1

        # cannot-verify preserved: puffery keeps null trust, stays unverifiable
        assert d["claims"][2]["verification_state"] == "unverifiable"
        assert d["claims"][2]["trust_score"] is None

        # three axes present and unmerged; no overall
        assert set(d["screening"]) == {"founder", "market", "idea_vs_market"}
        assert "overall" not in d["screening"]
        assert d["screening"]["market"]["rating"] == "bear"

        # decision explainable by a rule; deck-only founder<70 + bear => default pass
        assert d["decision"]["action"] == "pass"
        assert d["decision"]["rule_id"]

        # memo has a gap printed, explains which rule fired, and a bear case exists
        assert "Cap table: not disclosed" in d["memo"]["gaps"]
        assert d["memo"]["matched_rule_id"] == d["decision"]["rule_id"]
        assert len(d["adversarial"]["conditions"]) == 1
    finally:
        app.dependency_overrides.clear()


def test_unknown_opportunity_404():
    r = TestClient(app).get("/api/opportunities/00000000-0000-0000-0000-000000000000")
    assert r.status_code == 404


def test_name_query_matches():
    from services.api.main import _name_query_matches as m
    # exact + case/whitespace-insensitive: a name search finds the named person
    assert m("Shaurjya Mandal", "Shaurjya Mandal")
    assert m("shaurjya  mandal", "Shaurjya Mandal")
    assert m("Shaurjya", "Shaurjya Mandal")            # partial name still a name hit
    # does NOT match unrelated people a topic search would drag in
    assert not m("Shaurjya Mandal", "Jane Doe")
    assert not m("ai agents", "Shaurjya Mandal")       # topic query → no name hit → passes through
    assert not m("", "Shaurjya Mandal")
