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


def test_cross_source_same_handle_consolidates():
    """Consolidation: the same handle on another source is the same human -> one profile,
    so their evidence aggregates into a single score (user-chosen behavior)."""
    idx = PersonIndex()
    p = idx.create_person(Actor(handle="avaluo", source="github", name="avaluo"))
    res = resolve(Actor(handle="avaluo", source="cohorts", name="Ava Luo"), idx)
    assert isinstance(res, Matched) and res.person_id == p


def test_exact_full_name_consolidates_across_sources():
    idx = PersonIndex()
    p = idx.create_person(Actor(handle="al123", source="arxiv", name="Ada Lovelace"))
    res = resolve(Actor(handle="different", source="hackernews", name="Ada Lovelace"), idx)
    assert isinstance(res, Matched) and res.person_id == p


def test_weak_name_geo_match_stays_new():
    """Safety preserved: different handles + only a single-token name/geo do NOT merge."""
    idx = PersonIndex()
    idx.create_person(Actor(handle="alice", source="github", name="alice", geo="DACH"))
    res = resolve(Actor(handle="bob", source="hackernews", name="bob", geo="DACH"), idx)
    assert isinstance(res, New)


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
