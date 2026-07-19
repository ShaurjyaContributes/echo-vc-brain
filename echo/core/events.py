"""The event log — the spine (impl.md §Database › event, §Design rule).

Append-only: nothing is ever updated in place. Every score is a *projection* over these
events. `emit()` is the single write path; stores expose `append` + reads, never update/
delete. Two stores: InMemory (tests) and Sqlite (a real, durable DB — same interface as
the future Postgres+pgvector store, which swaps in for scale).
"""

import json
import sqlite3
from datetime import datetime, timezone
from typing import Protocol
from uuid import uuid4

from pydantic import BaseModel, ValidationError

from echo.core.enums import Tier
from echo.core.errors import EchoError


class EventError(EchoError):
    pass


class Event(BaseModel):
    id: str
    entity_type: str  # person | opportunity | claim | channel | signal | ...
    entity_id: str
    event_type: str  # e.g. evidence.observed, signal.observed, person.merged
    payload: dict
    source: str  # watcher id, agent id, or human:<user_id>
    occurred_at: datetime  # when it happened in the world
    observed_at: datetime  # when ECHO learned it — the gap is itself a feature


# Payload contract per event_type (impl.md: "validated against a registry on write").
_REQUIRED: dict[str, set[str]] = {
    "signal.observed": {"watcher_id", "external_id", "kind"},
    "person.created": {"canonical_name"},
    "person.alias_added": {"source", "external_id"},
    "person.merged": {"winner", "loser", "score", "features"},
    "person.channel_added": {"channel"},
}


class _EvidenceObservedPayload(BaseModel):
    """Strict payload model: a bad tier (e.g. 'T9') is rejected at the write boundary so
    it can never poison the append-only log and break every future projection."""

    model_config = {"extra": "forbid"}
    signal_type: str
    tier: Tier
    independence_group: str


# event_type -> strict payload model (values validated, extras forbidden). Others fall
# back to presence-of-required-keys above.
_PAYLOAD_MODELS: dict[str, type[BaseModel]] = {"evidence.observed": _EvidenceObservedPayload}


def _ensure_utc(dt: datetime) -> datetime:
    # Source timestamps are often naive; assume UTC so aware/naive never mix in projections.
    return dt if dt.tzinfo is not None else dt.replace(tzinfo=timezone.utc)


class EventStore(Protocol):
    def append(self, event: Event) -> None: ...
    def events_for(self, entity_type: str, entity_id: str) -> list[Event]: ...
    def all_events(self) -> list[Event]: ...


class InMemoryEventStore:
    def __init__(self) -> None:
        self._events: list[Event] = []

    def append(self, event: Event) -> None:
        self._events.append(event)

    def events_for(self, entity_type: str, entity_id: str) -> list[Event]:
        return [e for e in self._events if e.entity_type == entity_type and e.entity_id == entity_id]

    def all_events(self) -> list[Event]:
        return list(self._events)


class SqliteEventStore:
    """Durable append-only store on a real database. Only ever INSERTs — no UPDATE/DELETE
    exists anywhere in this class, which is the append-only guarantee at the code level."""

    def __init__(self, path: str = ":memory:") -> None:
        self._conn = sqlite3.connect(path)
        self._conn.executescript(
            "CREATE TABLE IF NOT EXISTS event ("
            "id TEXT PRIMARY KEY, entity_type TEXT, entity_id TEXT, event_type TEXT, "
            "payload TEXT, source TEXT, occurred_at TEXT, observed_at TEXT);"
            # Append-only enforced at the DB level: UPDATE/DELETE raise. Only INSERT is allowed.
            "CREATE TRIGGER IF NOT EXISTS event_no_update BEFORE UPDATE ON event "
            "BEGIN SELECT RAISE(FAIL, 'event log is append-only'); END;"
            "CREATE TRIGGER IF NOT EXISTS event_no_delete BEFORE DELETE ON event "
            "BEGIN SELECT RAISE(FAIL, 'event log is append-only'); END;"
        )
        self._conn.commit()

    def append(self, event: Event) -> None:
        self._conn.execute(
            "INSERT INTO event VALUES (?,?,?,?,?,?,?,?)",
            (event.id, event.entity_type, event.entity_id, event.event_type,
             json.dumps(event.payload), event.source,
             event.occurred_at.isoformat(), event.observed_at.isoformat()),
        )
        self._conn.commit()

    def _row_to_event(self, r: tuple) -> Event:
        return Event(
            id=r[0], entity_type=r[1], entity_id=r[2], event_type=r[3],
            payload=json.loads(r[4]), source=r[5],
            occurred_at=datetime.fromisoformat(r[6]), observed_at=datetime.fromisoformat(r[7]),
        )

    def events_for(self, entity_type: str, entity_id: str) -> list[Event]:
        rows = self._conn.execute(
            "SELECT * FROM event WHERE entity_type=? AND entity_id=? ORDER BY observed_at",
            (entity_type, entity_id),
        ).fetchall()
        return [self._row_to_event(r) for r in rows]

    def all_events(self) -> list[Event]:
        rows = self._conn.execute("SELECT * FROM event ORDER BY observed_at").fetchall()
        return [self._row_to_event(r) for r in rows]


class PostgresEventStore:
    """Production driver — same interface as the SQLite/InMemory stores, for scale + pgvector.
    Append-only enforced by a trigger that raises on UPDATE/DELETE."""

    def __init__(self, dsn: str) -> None:
        import psycopg  # guarded: tests don't need the driver installed

        self._conn = psycopg.connect(dsn, autocommit=True)
        self._conn.execute(
            "CREATE TABLE IF NOT EXISTS event ("
            "id TEXT PRIMARY KEY, entity_type TEXT, entity_id TEXT, event_type TEXT, "
            "payload JSONB, source TEXT, occurred_at TIMESTAMPTZ, observed_at TIMESTAMPTZ)"
        )
        self._conn.execute(
            "CREATE OR REPLACE FUNCTION event_append_only() RETURNS trigger AS "
            "$$ BEGIN RAISE EXCEPTION 'event log is append-only'; END; $$ LANGUAGE plpgsql"
        )
        self._conn.execute("DROP TRIGGER IF EXISTS event_no_mutate ON event")
        self._conn.execute(
            "CREATE TRIGGER event_no_mutate BEFORE UPDATE OR DELETE ON event "
            "FOR EACH ROW EXECUTE FUNCTION event_append_only()"
        )

    def append(self, event: Event) -> None:
        from psycopg.types.json import Jsonb  # correct JSONB binding (not a bare str)

        self._conn.execute(
            "INSERT INTO event VALUES (%s,%s,%s,%s,%s,%s,%s,%s)",
            (event.id, event.entity_type, event.entity_id, event.event_type,
             Jsonb(event.payload), event.source, event.occurred_at, event.observed_at),
        )

    def _to_event(self, r: tuple) -> Event:
        return Event(id=r[0], entity_type=r[1], entity_id=r[2], event_type=r[3],
                     payload=r[4], source=r[5], occurred_at=r[6], observed_at=r[7])

    def events_for(self, entity_type: str, entity_id: str) -> list[Event]:
        rows = self._conn.execute(
            "SELECT * FROM event WHERE entity_type=%s AND entity_id=%s ORDER BY observed_at",
            (entity_type, entity_id),
        ).fetchall()
        return [self._to_event(r) for r in rows]

    def all_events(self) -> list[Event]:
        rows = self._conn.execute("SELECT * FROM event ORDER BY observed_at").fetchall()
        return [self._to_event(r) for r in rows]


def emit(
    store: EventStore,
    *,
    entity_type: str,
    entity_id: str,
    event_type: str,
    payload: dict,
    source: str,
    occurred_at: datetime,
    observed_at: datetime | None = None,
) -> Event:
    """The ONLY way to write an event. Validates the payload against the registry."""
    model = _PAYLOAD_MODELS.get(event_type)
    if model is not None:
        try:
            model.model_validate(payload)
        except ValidationError as e:
            raise EventError(f"{event_type} payload invalid: {e}") from e
    else:
        required = _REQUIRED.get(event_type)
        if required is not None and not required.issubset(payload):
            raise EventError(f"{event_type} payload missing keys: {required - set(payload)}")

    event = Event(
        id=uuid4().hex,
        entity_type=entity_type,
        entity_id=entity_id,
        event_type=event_type,
        payload=payload,
        source=source,
        occurred_at=_ensure_utc(occurred_at),
        observed_at=_ensure_utc(observed_at or datetime.now(timezone.utc)),
    )
    store.append(event)
    return event
