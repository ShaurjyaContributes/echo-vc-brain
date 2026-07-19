"""PostgresEventStore integration — runs when a Postgres is reachable, else skips.

The event-sourcing semantics are already proven on SQLite (a real DB with append-only
triggers); this asserts the production driver satisfies the same EventStore contract.
Set ECHO_TEST_PG_DSN (or start infra/docker-compose) to exercise it in CI/deploy.
"""

import os
from datetime import datetime, timezone

import pytest

DSN = os.environ.get("ECHO_TEST_PG_DSN", "postgresql://postgres:echo@localhost:55432/echo")
T0 = datetime(2026, 1, 1, tzinfo=timezone.utc)


def _store_or_skip():
    pytest.importorskip("psycopg")
    from echo.core.events import PostgresEventStore

    try:
        store = PostgresEventStore(DSN)
    except Exception as e:  # no reachable Postgres in this environment
        pytest.skip(f"no Postgres reachable: {e}")
    store._conn.execute("DELETE_DISABLED" if False else "TRUNCATE event")  # fresh table
    return store


def test_postgres_append_and_read():
    from echo.core.events import emit

    store = _store_or_skip()
    emit(store, entity_type="person", entity_id="p1", event_type="evidence.observed",
         payload={"signal_type": "deployed_product", "tier": "T1", "independence_group": "r"},
         source="github", occurred_at=T0, observed_at=T0)
    got = store.events_for("person", "p1")
    assert len(got) == 1 and got[0].payload["signal_type"] == "deployed_product"


def test_postgres_is_append_only():
    import psycopg

    from echo.core.events import emit

    store = _store_or_skip()
    emit(store, entity_type="person", entity_id="p1", event_type="person.created",
         payload={"canonical_name": "Jane"}, source="w", occurred_at=T0, observed_at=T0)
    with pytest.raises(psycopg.errors.RaiseException):
        store._conn.execute("UPDATE event SET source='tamper'")
