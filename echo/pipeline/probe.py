"""Cold-start probe path (spec §6). Thin footprint -> issue a probe with a frozen rubric
-> founder submits an artefact -> grade against the frozen rubric -> a passing artefact
enters as T1 evidence and the interval narrows. No special scoring path: probe evidence
is scored by the same FounderScorer as any other artefact.
"""

import hashlib
import json
from datetime import datetime
from uuid import uuid4

from echo.agents.probe import generate_probe, grade_probe
from echo.core.enums import ProbeKind, Tier
from echo.core.events import EventStore, emit
from echo.core.models import Probe, ProbeGrade, RubricItem
from echo.llm.client import LLMClient
from echo.memory.projections import founder_evidence
from echo.scoring.founder import evidence_mass

COLDSTART_THRESHOLD = 1.2  # ECHO_COLDSTART_THRESHOLD default

# Probe artefacts map to allowlisted, credential-free founder features. All enter as T1.
PROBE_SIGNAL_TYPE = {
    ProbeKind.scoping_memo: "technical_writing",
    ProbeKind.build_task: "deployed_product",
    ProbeKind.domain_questions: "technical_writing",
    ProbeKind.async_interview: "technical_writing",
}


def is_cold_start(store: EventStore, person_id: str, as_of: datetime, threshold: float = COLDSTART_THRESHOLD) -> bool:
    return evidence_mass(founder_evidence(store, person_id, as_of)) < threshold


def freeze_rubric(rubric: list[RubricItem]) -> str:
    """Hash the rubric so tampering after the artefact is submitted is detectable."""
    payload = [{"criterion": r.criterion, "max_points": r.max_points} for r in rubric]
    return hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()


def issue_probe(
    store: EventStore, person_id: str, dossier: str, client: LLMClient, as_of: datetime,
    threshold: float = COLDSTART_THRESHOLD,
) -> Probe | None:
    """Issue a probe only when the person is genuinely cold-start; otherwise None."""
    if not is_cold_start(store, person_id, as_of, threshold):
        return None
    spec = generate_probe(dossier, client)
    probe = Probe(
        id=uuid4().hex, person_id=person_id, token=uuid4().hex,
        kind=spec.kind, spec=spec, rubric_hash=freeze_rubric(spec.rubric),
    )
    emit(store, entity_type="probe", entity_id=probe.id, event_type="probe.issued",
         payload={"person_id": person_id, "kind": spec.kind.value, "rubric_hash": probe.rubric_hash},
         source="probe_generator", occurred_at=as_of)
    return probe


def submit_probe(store: EventStore, probe: Probe, artefact: str, client: LLMClient, as_of: datetime) -> ProbeGrade:
    # Idempotent: a probe grades exactly once; a re-submit returns the existing grade and
    # emits no second evidence event (the append-only log must not be double-written).
    if probe.grade is not None:
        return probe.grade

    # Integrity: the rubric being graded is byte-identical to the one frozen at issue time.
    if freeze_rubric(probe.spec.rubric) != probe.rubric_hash:
        raise ValueError("probe rubric changed after issue — refusing to grade")

    grade = grade_probe(probe.spec.rubric, artefact, client)
    probe.grade = grade
    if grade.passed:
        emit(store, entity_type="person", entity_id=probe.person_id, event_type="evidence.observed",
             payload={"signal_type": PROBE_SIGNAL_TYPE[probe.kind], "tier": Tier.T1.value,
                      "independence_group": f"probe:{probe.id}"},
             source="probe_grader", occurred_at=as_of)
    return grade
