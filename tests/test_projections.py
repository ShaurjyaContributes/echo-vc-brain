"""Founder Score as a projection: persists across ventures, reproducible on replay."""

from datetime import datetime, timezone

from echo.core.events import InMemoryEventStore, SqliteEventStore, emit
from echo.memory.projections import project_founder_score

AS_OF = datetime(2026, 6, 1, tzinfo=timezone.utc)


def _evidence(store, pid, signal_type, tier, group, when):
    emit(store, entity_type="person", entity_id=pid, event_type="evidence.observed",
         payload={"signal_type": signal_type, "tier": tier, "independence_group": group},
         source="github", occurred_at=when, observed_at=when)


def test_projection_reproducible_on_replay():
    store = InMemoryEventStore()
    _evidence(store, "p1", "deployed_product", "T1", "repo", datetime(2026, 5, 1, tzinfo=timezone.utc))
    a = project_founder_score(store, "p1", AS_OF)
    b = project_founder_score(store, "p1", AS_OF)
    assert a.model_dump() == b.model_dump()


def test_score_persists_and_grows_across_ventures():
    """Same Person, evidence added over two ventures -> score never resets, accumulates."""
    store = InMemoryEventStore()
    _evidence(store, "p1", "deployed_product", "T1", "repo-a", datetime(2026, 5, 1, tzinfo=timezone.utc))
    first = project_founder_score(store, "p1", AS_OF)

    # a later, independent artefact from a second venture
    _evidence(store, "p1", "launch", "T2", "hn-launch", datetime(2026, 5, 20, tzinfo=timezone.utc))
    second = project_founder_score(store, "p1", AS_OF)

    assert second.headline >= first.headline
    assert second.shipping >= first.shipping


def test_projection_works_on_real_sqlite_db():
    store = SqliteEventStore()
    _evidence(store, "p1", "paper_first_author", "T2", "arxiv-1", datetime(2026, 5, 1, tzinfo=timezone.utc))
    score = project_founder_score(store, "p1", AS_OF)
    assert score.depth > 0
    assert score.interval_lo <= score.headline <= score.interval_hi
