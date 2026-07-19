"""Ingestion: RawSignal -> resolve actor to a Person -> emit evidence onto that Person.

Idempotent by (watcher_id, external_id): re-crawling the same window produces zero new
events. Ambiguous identity matches create a provisional person and are flagged for the
review queue rather than auto-merged or dropped.
"""

from dataclasses import dataclass, field

from echo.core.events import EventStore, emit
from echo.identity.resolve import Actor, Ambiguous, Matched, New, PersonIndex, resolve
from echo.watchers.base import RawSignal


@dataclass
class IngestResult:
    person_id: str
    created: bool
    needs_review: bool = False
    duplicate: bool = False


@dataclass
class ReviewQueue:
    items: list[tuple[str, list[tuple[str, float]]]] = field(default_factory=list)


def _already_ingested(store: EventStore, signal: RawSignal) -> bool:
    key = (signal.watcher_id, signal.external_id)
    return any(
        e.event_type == "signal.observed"
        and (e.payload.get("watcher_id"), e.payload.get("external_id")) == key
        for e in store.all_events()
    )


def ingest(signal: RawSignal, store: EventStore, index: PersonIndex, review: ReviewQueue) -> IngestResult:
    if _already_ingested(store, signal):
        return IngestResult(person_id="", created=False, duplicate=True)

    actor = Actor(handle=signal.actor_handle, source=signal.watcher_id, name=signal.actor_name, geo=signal.geo)
    resolution = resolve(actor, index)

    created = False
    needs_review = False
    if isinstance(resolution, Matched):
        person_id = resolution.person_id
        # Consolidation: attach this source's handle so the person accrues all their aliases
        # (and evidence) across sources, and future signals resolve here deterministically.
        if (signal.watcher_id, signal.actor_handle) not in index.get(person_id).aliases:
            index.add_alias(person_id, signal.watcher_id, signal.actor_handle)
            emit(store, entity_type="person", entity_id=person_id, event_type="person.alias_added",
                 payload={"source": signal.watcher_id, "external_id": signal.actor_handle},
                 source=signal.watcher_id, occurred_at=signal.occurred_at)
    elif isinstance(resolution, Ambiguous):
        person_id = index.create_person(actor)  # provisional; do not auto-merge
        review.items.append((person_id, resolution.candidates))
        created = needs_review = True
    else:  # New
        assert isinstance(resolution, New)
        person_id = index.create_person(actor)
        created = True

    if created:
        emit(store, entity_type="person", entity_id=person_id, event_type="person.created",
             payload={"canonical_name": actor.name or actor.handle}, source=signal.watcher_id,
             occurred_at=signal.occurred_at)

    emit(store, entity_type="person", entity_id=person_id, event_type="signal.observed",
         payload={"watcher_id": signal.watcher_id, "external_id": signal.external_id, "kind": signal.kind},
         source=signal.watcher_id, occurred_at=signal.occurred_at)

    emit(store, entity_type="person", entity_id=person_id, event_type="evidence.observed",
         payload={"signal_type": signal.signal_type, "tier": signal.tier.value,
                  "independence_group": signal.independence_group},
         source=signal.watcher_id, occurred_at=signal.occurred_at)

    if signal.channel:
        emit(store, entity_type="person", entity_id=person_id, event_type="person.channel_added",
             payload={"channel": signal.channel}, source=signal.watcher_id, occurred_at=signal.occurred_at)

    return IngestResult(person_id=person_id, created=created, needs_review=needs_review)
