"""Identity resolution: fixed-weight scoring, deterministic exact match, safe reversible merge."""

from datetime import datetime, timezone

from echo.core.events import InMemoryEventStore
from echo.identity.resolve import (
    Actor,
    Ambiguous,
    Matched,
    New,
    PersonIndex,
    classify,
    merge,
    resolve,
    revert_last_merge,
    score_pair,
)

T0 = datetime(2026, 1, 1, tzinfo=timezone.utc)


def test_score_bands_fixed_weights():
    # broad corroboration required for auto; a couple of legs are NOT enough
    assert classify(score_pair({"handle": 1, "name": 1, "geo": 1, "co_occurrence": 1, "embedding": 1})) == "auto"
    assert classify(score_pair({"handle": 0.5, "name": 1, "geo": 1, "co_occurrence": 1, "embedding": 1})) == "review"
    assert classify(score_pair({"handle": 0.0, "name": 1, "geo": 1})) == "new"  # name+geo alone = safe New


def test_exact_same_source_handle_is_deterministic_match():
    idx = PersonIndex()
    idx.create_person(Actor(handle="jdoe", source="github", name="Jane Doe", geo="DACH"))
    res = resolve(Actor(handle="jdoe", source="github"), idx)  # even with no other data
    assert isinstance(res, Matched)


def test_lone_cross_source_handle_does_not_auto_merge():
    """B1 regression: a shared handle on a different platform + name + geo is NOT enough
    to auto-merge two possibly-different people — it needs the strong corroborating legs."""
    idx = PersonIndex()
    idx.create_person(Actor(handle="jdoe", source="github", name="Jane Doe", geo="DACH"))
    res = resolve(Actor(handle="jdoe", source="twitter", name="Jane Doe", geo="DACH"), idx)
    assert not isinstance(res, Matched)  # New (too weak) — never a silent auto-merge


def test_review_band_with_full_corroboration():
    idx = PersonIndex()
    idx.create_person(Actor(handle="jdoe", source="github", name="Jane Doe", geo="DACH"))
    res = resolve(
        Actor(handle="jdoe", source="twitter", name="Jane Doe", geo="DACH"),
        idx, embedding_cosine=1.0, co_occurrence=1.0,
    )
    assert isinstance(res, Ambiguous)  # lands in the review queue, not auto-merged


def test_resolve_new_when_nothing_matches():
    idx = PersonIndex()
    idx.create_person(Actor(handle="jdoe", source="github"))
    assert isinstance(resolve(Actor(handle="someone_else", source="github"), idx), New)


def test_merge_is_reversible_without_misrouting():
    idx = PersonIndex()
    store = InMemoryEventStore()
    p1 = idx.create_person(Actor(handle="jdoe", source="github", name="Jane Doe"))
    p2 = idx.create_person(Actor(handle="jdoe", source="twitter", name="Jane Doe"))

    merge(idx, store, p1, p2, score=0.7, features={"handle": 0.5}, occurred_at=T0)
    assert idx.get(p2).merged_into == p1
    assert any(e.event_type == "person.merged" for e in store.all_events())
    assert ("twitter", "jdoe") in idx.get(p1).aliases  # copied onto winner

    revert_last_merge(idx, p1, p2)
    assert idx.get(p2).merged_into is None
    assert p2 in idx.all_ids()
    assert ("twitter", "jdoe") not in idx.get(p1).aliases  # copy removed, no mis-routing
    assert ("github", "jdoe") in idx.get(p1).aliases  # winner keeps its own
