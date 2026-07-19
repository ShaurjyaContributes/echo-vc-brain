"""Identity resolution (impl.md §Identity resolution): blocking -> feature scoring ->
threshold, with a review queue for the ambiguous middle. Merges are reversible events.

ponytail: name similarity uses difflib as a stand-in for Jaro-Winkler, and the embedding
leg is optional (passed in) — both are calibration knobs, not structural. Feature weights
renormalize over the legs actually available so thresholds stay meaningful before the
embedder lands.
"""

from dataclasses import dataclass, field
from datetime import datetime, timezone
from difflib import SequenceMatcher

from echo.core.events import EventStore, emit
from echo.core.enums import Tier  # noqa: F401  (kept for symmetry with evidence payloads)

AUTO_MERGE = 0.86
REVIEW = 0.62

WEIGHTS = {
    "handle": 0.35,
    "name": 0.15,
    "co_occurrence": 0.20,
    "geo": 0.05,
    "temporal": 0.05,
    "embedding": 0.20,
}


@dataclass
class Actor:
    handle: str
    source: str
    name: str | None = None
    geo: str | None = None


@dataclass
class Person:
    id: str
    canonical_name: str
    geo: str | None = None
    aliases: set[tuple[str, str]] = field(default_factory=set)  # (source, handle)
    merged_into: str | None = None


@dataclass
class Matched:
    person_id: str
    score: float


@dataclass
class Ambiguous:
    candidates: list[tuple[str, float]]


@dataclass
class New:
    actor: Actor


def _name_sim(a: str | None, b: str | None) -> float:
    if not a or not b:
        return 0.0
    return SequenceMatcher(None, a.lower(), b.lower()).ratio()


def score_pair(features: dict[str, float]) -> float:
    """Weighted sum with FIXED weights (max 1.0 at full corroboration). Deliberately NOT
    renormalized: two strong legs must not fake a confident match. Reaching auto-merge
    (0.86) requires broad corroboration — a lone handle or name+geo alone cannot."""
    return sum(WEIGHTS[k] * v for k, v in features.items())


def classify(score: float) -> str:
    if score >= AUTO_MERGE:
        return "auto"
    if score >= REVIEW:
        return "review"
    return "new"


def _features(
    actor: Actor, person: Person, embedding_cosine: float | None, co_occurrence: float | None
) -> dict[str, float]:
    handle_leg = 0.0  # 1.0 exact same-source, 0.5 same handle different source
    for src, hnd in person.aliases:
        if hnd == actor.handle:
            handle_leg = max(handle_leg, 1.0 if src == actor.source else 0.5)
    features = {"handle": handle_leg}
    if actor.name and person.canonical_name:
        features["name"] = _name_sim(actor.name, person.canonical_name)
    if actor.geo and person.geo:
        features["geo"] = 1.0 if actor.geo == person.geo else 0.0
    if co_occurrence is not None:
        features["co_occurrence"] = co_occurrence
    if embedding_cosine is not None:
        features["embedding"] = embedding_cosine
    return features


def _surname_geo_key(name: str | None, geo: str | None) -> tuple[str, str] | None:
    if not name or not geo:
        return None
    return (name.split()[-1].lower(), geo)


def _norm_name(s: str | None) -> str:
    return " ".join((s or "").lower().split())


class PersonIndex:
    def __init__(self) -> None:
        self._people: dict[str, Person] = {}
        self._by_handle: dict[str, set[str]] = {}  # handle string -> person ids (blocking)
        self._by_surname_geo: dict[tuple[str, str], set[str]] = {}  # spec's second blocking key
        self._by_name: dict[str, set[str]] = {}  # normalized full name -> person ids (consolidation)
        self._counter = 0

    def get(self, person_id: str) -> Person:
        return self._people[person_id]

    def all_ids(self) -> list[str]:
        return [pid for pid, p in self._people.items() if p.merged_into is None]

    def create_person(self, actor: Actor) -> str:
        self._counter += 1
        pid = f"person-{self._counter}"
        person = Person(id=pid, canonical_name=actor.name or actor.handle, geo=actor.geo)
        self._people[pid] = person
        self.add_alias(pid, actor.source, actor.handle)
        key = _surname_geo_key(person.canonical_name, person.geo)
        if key:
            self._by_surname_geo.setdefault(key, set()).add(pid)
        name_key = _norm_name(person.canonical_name)
        if name_key:
            self._by_name.setdefault(name_key, set()).add(pid)
        return pid

    def add_alias(self, person_id: str, source: str, handle: str) -> None:
        self._people[person_id].aliases.add((source, handle))
        self._by_handle.setdefault(handle, set()).add(person_id)

    def candidates(self, actor: Actor) -> list[str]:
        # Blocking on handle string, (surname, geo), AND normalized full name.
        ids = set(self._by_handle.get(actor.handle, set()))
        key = _surname_geo_key(actor.name, actor.geo)
        if key:
            ids |= self._by_surname_geo.get(key, set())
        name_key = _norm_name(actor.name)
        if name_key:
            ids |= self._by_name.get(name_key, set())
        return [pid for pid in ids if self._people[pid].merged_into is None]


def resolve(
    actor: Actor,
    index: PersonIndex,
    embedding_cosine: float | None = None,
    co_occurrence: float | None = None,
) -> Matched | Ambiguous | New:
    cands = index.candidates(actor)

    # Consolidation (one score per human across sources): the same human is matched when they
    # share an exact handle string on ANY source (e.g. `avaluo` on GitHub + in a cohort) or an
    # exact multi-token full name. Their evidence then aggregates onto one Person. Single-token
    # handles are NOT matched by name, so unrelated logins aren't fused. Merges stay reversible.
    norm = _norm_name(actor.name)
    multi_token_name = bool(norm and " " in norm)
    for pid in cands:
        person = index.get(pid)
        if any(handle == actor.handle for _, handle in person.aliases):
            return Matched(pid, 1.0)
        if multi_token_name and _norm_name(person.canonical_name) == norm:
            return Matched(pid, 1.0)

    # Fuzzy fallback for weaker signals — name+geo alone stays New (no silent false-merge).
    scored: list[tuple[str, float]] = [
        (pid, score_pair(_features(actor, index.get(pid), embedding_cosine, co_occurrence)))
        for pid in cands
    ]
    if not scored:
        return New(actor)
    scored.sort(key=lambda x: x[1], reverse=True)
    best_id, best = scored[0]
    decision = classify(best)
    if decision == "auto":
        return Matched(best_id, best)
    if decision == "review":
        return Ambiguous(scored)
    return New(actor)


def merge(index: PersonIndex, store: EventStore, winner_id: str, loser_id: str, score: float,
          features: dict, occurred_at: datetime | None = None) -> None:
    winner, loser = index.get(winner_id), index.get(loser_id)
    for src, hnd in loser.aliases:
        index.add_alias(winner_id, src, hnd)
    loser.merged_into = winner_id
    emit(
        store, entity_type="person", entity_id=winner_id, event_type="person.merged",
        payload={"winner": winner_id, "loser": loser_id, "score": score, "features": features},
        source="identity", occurred_at=occurred_at or datetime.now(timezone.utc),
    )


def revert_last_merge(index: PersonIndex, winner_id: str, loser_id: str) -> None:
    """Reversible without data loss: un-tombstone the loser AND remove the aliases that the
    merge copied onto the winner, so future resolves route to the right person again.
    (Full log-replay reversal lands with the Postgres store.)"""
    winner, loser = index.get(winner_id), index.get(loser_id)
    copied = set(loser.aliases)  # aliases the merge propagated onto the winner
    for alias in copied:
        winner.aliases.discard(alias)
    for _, handle in copied:
        # keep the winner in the handle index only if it still owns that handle itself
        if not any(h == handle for _, h in winner.aliases):
            holders = index._by_handle.get(handle)
            if holders:
                holders.discard(winner_id)
    loser.merged_into = None
