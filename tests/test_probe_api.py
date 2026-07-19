"""M4 API: cold person -> issue probe -> founder submits -> graded -> score narrows.
Also proves the rubric is never exposed on the founder-facing endpoint."""

from fastapi.testclient import TestClient

from echo.llm.client import FakeClient
from services.api.main import app, get_client

THIN_REPO = {
    "id": 555, "owner": "coldfounder", "owner_name": "Cole Start", "geo": "US_east",
    "html_url": "https://github.com/coldfounder/thing", "created_at": "2026-03-01T00:00:00+00:00",
    "has_release": True,  # single T1 artefact -> below cold-start threshold
}
SPEC = {
    "kind": "build_task", "prompt": "Ship a tiny tool for your own users.",
    "expected_artefact": "repo link", "time_box_minutes": 45,
    "rubric": [{"criterion": "works", "max_points": 10}], "anti_llm_controls": ["your own users"],
}
GRADE = {"scores": [{"criterion": "works", "points": 9, "rationale": "runs"}]}


def test_cold_start_probe_flow():
    client = TestClient(app)
    try:
        app.dependency_overrides[get_client] = lambda: FakeClient([])  # ingest uses no LLM
        pid = client.post("/api/ingest", json={"watcher": "github", "items": [THIN_REPO]}).json()["person_ids"][0]
        before = client.get(f"/api/persons/{pid}").json()["founder_score"]

        app.dependency_overrides[get_client] = lambda: FakeClient([SPEC])
        probe = client.post(f"/api/persons/{pid}/probe").json()
        token = probe["token"]

        # founder-facing spec must NOT leak the rubric
        spec = client.get(f"/api/probes/{token}").json()
        assert "rubric" not in spec and spec["kind"] == "build_task"

        app.dependency_overrides[get_client] = lambda: FakeClient([GRADE])
        result = client.post(f"/api/probes/{token}/submit", json={"artefact": "my repo"}).json()
        assert result["grade"]["passed"]
        assert result["founder_score"]["confidence"] > before["confidence"]
    finally:
        app.dependency_overrides.clear()
