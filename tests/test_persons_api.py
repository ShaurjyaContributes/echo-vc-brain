"""M3 API: ingest watcher items -> founder profile persists across ventures."""

from fastapi.testclient import TestClient

from services.api.main import app

REPO = {
    "id": 7, "owner": "jdoe", "owner_name": "Jane Doe", "geo": "DACH",
    "html_url": "https://github.com/jdoe/thing", "created_at": "2026-03-01T00:00:00+00:00",
    "has_release": True, "commits_per_day": 3.0,
}


def test_ingest_then_founder_profile():
    client = TestClient(app)
    r = client.post("/api/ingest", json={"watcher": "github", "items": [REPO]})
    assert r.status_code == 200
    pid = r.json()["person_ids"][0]

    profile = client.get(f"/api/persons/{pid}").json()
    assert profile["canonical_name"] == "Jane Doe"
    fs = profile["founder_score"]
    assert fs["shipping"] > 0
    assert fs["interval_lo"] <= fs["headline"] <= fs["interval_hi"]


def test_unknown_person_404():
    assert TestClient(app).get("/api/persons/nope").status_code == 404
