"""Event log: append-only, single write path, durable round-trip on a real DB."""

from datetime import datetime, timezone

import pytest

from echo.core.events import EventError, InMemoryEventStore, SqliteEventStore, emit

T0 = datetime(2026, 1, 1, tzinfo=timezone.utc)


def _emit(store):
    return emit(
        store, entity_type="person", entity_id="p1", event_type="evidence.observed",
        payload={"signal_type": "deployed_product", "tier": "T1", "independence_group": "repo"},
        source="github", occurred_at=T0, observed_at=T0,
    )


def test_emit_appends_and_reads_back_in_memory():
    store = InMemoryEventStore()
    ev = _emit(store)
    assert store.events_for("person", "p1") == [ev]


def test_emit_rejects_missing_payload_keys():
    store = InMemoryEventStore()
    with pytest.raises(EventError):
        emit(store, entity_type="person", entity_id="p1", event_type="evidence.observed",
             payload={"tier": "T1"}, source="github", occurred_at=T0)


def test_stores_are_append_only():
    # The append-only guarantee at the code level: no update/delete on any store.
    for store in (InMemoryEventStore(), SqliteEventStore()):
        assert not hasattr(store, "update")
        assert not hasattr(store, "delete")


def test_sqlite_durable_roundtrip_preserves_types():
    store = SqliteEventStore()
    ev = _emit(store)
    got = store.events_for("person", "p1")[0]
    assert got.id == ev.id
    assert got.occurred_at == T0  # datetime survives the DB round-trip
    assert got.payload["signal_type"] == "deployed_product"


def test_emit_coerces_naive_timestamp_to_utc():
    # B3 regression: a naive source timestamp is normalized so projections never mix
    # aware/naive datetimes and crash on replay.
    store = InMemoryEventStore()
    ev = emit(store, entity_type="person", entity_id="p1", event_type="evidence.observed",
              payload={"signal_type": "deployed_product", "tier": "T1", "independence_group": "r"},
              source="github", occurred_at=datetime(2026, 3, 1))  # no tzinfo
    assert ev.occurred_at.tzinfo is not None


def test_emit_rejects_invalid_tier():
    # B5 regression: a bad enum value can never enter the immutable log.
    store = InMemoryEventStore()
    with pytest.raises(EventError):
        emit(store, entity_type="person", entity_id="p1", event_type="evidence.observed",
             payload={"signal_type": "x", "tier": "T9_FAKE", "independence_group": "r"},
             source="github", occurred_at=T0)


def test_sqlite_append_only_enforced_by_db_triggers():
    # M1 regression: UPDATE/DELETE on the event log are refused at the database level.
    import sqlite3

    store = SqliteEventStore()
    _emit(store)
    with pytest.raises(sqlite3.Error):
        store._conn.execute("UPDATE event SET source='tamper'")
    with pytest.raises(sqlite3.Error):
        store._conn.execute("DELETE FROM event")
