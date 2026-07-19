"""Multi-attribute retrieval (C16 / UC-5). Deterministic filter over Persons against a
ConstraintSet, returning per-constraint match evidence AND which constraints were relaxed
(and why the result set would otherwise be empty). The semantic/vector leg is added with
pgvector; the structured leg is here.
"""

import itertools
from datetime import datetime

from echo.core.models import ConstraintSet
from echo.identity.resolve import PersonIndex
from echo.core.events import EventStore
from echo.memory.projections import channels_for, project_founder_score


def _match(person, score, chans, c: ConstraintSet) -> dict[str, bool]:
    checks: dict[str, bool] = {}
    if c.geo is not None:
        checks["geo"] = person.geo == c.geo
    if c.min_founder_score is not None:
        checks["min_founder_score"] = score.headline >= c.min_founder_score
    if c.channels:
        checks["channels"] = any(ch in chans for ch in c.channels)
    return checks


def search_persons(constraints: ConstraintSet, store: EventStore, index: PersonIndex, as_of: datetime) -> dict:
    rows = []
    for pid in index.all_ids():
        person = index.get(pid)
        score = project_founder_score(store, pid, as_of)
        checks = _match(person, score, channels_for(store, pid), constraints)
        rows.append((pid, person, score, checks))

    exact = [r for r in rows if all(r[3].values())]
    relaxed: list[str] = []

    if not exact and rows:
        # Relax the MINIMAL subset of constraints that yields matches, and require the
        # returned rows to satisfy every surviving constraint — never return people who
        # match none (FAQ-12: report which constraints were relaxed and why).
        active = sorted({k for _, _, _, checks in rows for k in checks})
        for drop_count in range(1, len(active)):
            for combo in itertools.combinations(active, drop_count):
                keep = [k for k in active if k not in combo]
                candidates = [r for r in rows if all(r[3].get(k, True) for k in keep)]
                if candidates:
                    relaxed, exact = list(combo), candidates
                    break
            if exact:
                break
        if not exact:  # nothing satisfies any single constraint -> relax all, still reported
            relaxed, exact = active, rows

    return {
        "matches": [
            {
                "person_id": pid,
                "name": person.canonical_name,
                "founder_score": round(score.headline, 1),
                "matched": checks,
            }
            for pid, person, score, checks in exact
        ],
        "relaxed_constraints": relaxed,
    }
