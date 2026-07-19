"""Projections over the event log. A score is a *view*, never stored state.

Because evidence events attach to the Person (not an Opportunity), the Founder Score
carries across ventures for free — and replaying the log reproduces it exactly.
"""

from datetime import datetime

from echo.core.enums import Tier
from echo.core.events import EventStore
from echo.core.models import FounderScore, ScoringEvidence
from echo.scoring.founder import score_founder


def founder_evidence(store: EventStore, person_id: str, as_of: datetime) -> list[ScoringEvidence]:
    evidence: list[ScoringEvidence] = []
    for e in store.events_for("person", person_id):
        if e.event_type != "evidence.observed":
            continue
        age_days = max(0.0, (as_of - e.occurred_at).total_seconds() / 86400.0)
        evidence.append(
            ScoringEvidence(
                signal_type=e.payload["signal_type"],
                tier=Tier(e.payload["tier"]),
                independence_group=e.payload["independence_group"],
                age_days=age_days,
            )
        )
    return evidence


def project_founder_score(store: EventStore, person_id: str, as_of: datetime) -> FounderScore:
    return score_founder(founder_evidence(store, person_id, as_of))


def ventures_for(store: EventStore, person_id: str) -> list[str]:
    """Opportunity ids this person has appeared in — the persistence the UI must show."""
    seen: list[str] = []
    for e in store.events_for("person", person_id):
        opp = e.payload.get("opportunity_id")
        if opp and opp not in seen:
            seen.append(opp)
    return seen


def channels_for(store: EventStore, person_id: str) -> list[str]:
    """'How we found them' — the sourcing-graph channels a person entered through."""
    return [
        e.payload["channel"]
        for e in store.events_for("person", person_id)
        if e.event_type == "person.channel_added"
    ]
