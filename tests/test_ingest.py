"""Ingestion end to end: signal -> identity -> evidence event -> founder score, idempotent."""

from datetime import datetime, timezone

from echo.core.events import InMemoryEventStore
from echo.identity.resolve import PersonIndex
from echo.memory.ingest import ReviewQueue, ingest
from echo.memory.projections import channels_for, project_founder_score
from echo.watchers import CohortWatcher, GitHubWatcher

AS_OF = datetime(2026, 6, 1, tzinfo=timezone.utc)

REPO = {
    "id": 1, "owner": "jdoe", "owner_name": "Jane Doe", "geo": "DACH",
    "html_url": "https://github.com/jdoe/thing", "created_at": "2026-03-01T00:00:00+00:00",
    "has_release": True, "commits_per_day": 3.0,
}


def _fresh():
    return InMemoryEventStore(), PersonIndex(), ReviewQueue()


def test_ingest_creates_person_and_scores():
    store, idx, review = _fresh()
    sig = GitHubWatcher().to_signals(REPO)[0]  # release.published -> deployed_product T1
    res = ingest(sig, store, idx, review)
    assert res.created and res.person_id
    assert project_founder_score(store, res.person_id, AS_OF).shipping > 0


def test_ingest_is_idempotent():
    store, idx, review = _fresh()
    sig = GitHubWatcher().to_signals(REPO)[0]
    ingest(sig, store, idx, review)
    before = len(store.all_events())
    dup = ingest(sig, store, idx, review)
    assert dup.duplicate
    assert len(store.all_events()) == before  # zero new rows on re-crawl


def test_second_signal_matches_same_person_score_persists():
    store, idx, review = _fresh()
    sigs = GitHubWatcher().to_signals(REPO)  # release + velocity, same actor
    r1 = ingest(sigs[0], store, idx, review)
    first = project_founder_score(store, r1.person_id, AS_OF).shipping

    r2 = ingest(sigs[1], store, idx, review)  # repo.velocity, resolves to same person
    assert r2.person_id == r1.person_id  # identity held -> score never reset
    assert project_founder_score(store, r1.person_id, AS_OF).shipping >= first


def test_cross_source_evidence_aggregates_into_one_score():
    """One score per human: a GitHub signal + a same-handle cohort signal land on ONE person,
    and the combined score is >= either alone (evidence-additive, not averaged)."""
    from datetime import datetime, timezone

    from echo.core.events import emit
    from echo.watchers import CohortWatcher

    store, idx, review = _fresh()
    gh = GitHubWatcher().to_signals(REPO)[0]  # owner "jdoe"
    r1 = ingest(gh, store, idx, review)
    solo = project_founder_score(store, r1.person_id, AS_OF).headline

    cohort = CohortWatcher().to_signals(
        {"program": "YC W25", "member_handle": "jdoe", "member_name": "Jane Doe",
         "joined_at": "2026-01-05T00:00:00+00:00"}
    )[0]
    r2 = ingest(cohort, store, idx, review)

    assert r2.person_id == r1.person_id  # consolidated onto one profile
    assert "YC W25" in channels_for(store, r1.person_id)
    assert project_founder_score(store, r1.person_id, AS_OF).headline >= solo  # additive, not averaged


def test_cohort_ingest_records_channel():
    store, idx, review = _fresh()
    sig = CohortWatcher().to_signals(
        {"program": "MIT delta v", "member_handle": "jdoe", "member_name": "Jane Doe",
         "joined_at": "2026-01-05T00:00:00+00:00"}
    )[0]
    res = ingest(sig, store, idx, review)
    assert "MIT delta v" in channels_for(store, res.person_id)
