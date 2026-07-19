"""Cold-start probe pipeline: detect thin footprint, freeze the rubric, grade, narrow."""

from datetime import datetime, timezone

import pytest

from echo.core.events import InMemoryEventStore, emit
from echo.core.models import RubricItem
from echo.llm.client import FakeClient
from echo.memory.projections import project_founder_score
from echo.pipeline.probe import freeze_rubric, is_cold_start, issue_probe, submit_probe

AS_OF = datetime(2026, 6, 1, tzinfo=timezone.utc)
WHEN = datetime(2026, 5, 1, tzinfo=timezone.utc)

SPEC = {
    "kind": "build_task",
    "prompt": "Ship a tiny CLI that queries your own users' data.",
    "expected_artefact": "a public repo link",
    "time_box_minutes": 45,
    "rubric": [{"criterion": "works", "max_points": 10}, {"criterion": "clean", "max_points": 5}],
    "anti_llm_controls": ["tie the task to your own users"],
}
GRADE_PASS = {"scores": [{"criterion": "works", "points": 8, "rationale": "runs"},
                         {"criterion": "clean", "points": 4, "rationale": "tidy"}]}


def _thin(store, pid="p1"):
    emit(store, entity_type="person", entity_id=pid, event_type="evidence.observed",
         payload={"signal_type": "deployed_product", "tier": "T0", "independence_group": "solo"},
         source="deck", occurred_at=WHEN)


def _rich(store, pid="p1"):
    for st, tier, grp in [("deployed_product", "T1", "a"), ("paper_first_author", "T2", "b"),
                          ("team_formation", "T2", "c")]:
        emit(store, entity_type="person", entity_id=pid, event_type="evidence.observed",
             payload={"signal_type": st, "tier": tier, "independence_group": grp},
             source="w", occurred_at=WHEN)


def test_cold_start_detection():
    store = InMemoryEventStore()
    _thin(store)
    assert is_cold_start(store, "p1", AS_OF)


def test_rich_person_is_not_cold_start_and_gets_no_probe():
    store = InMemoryEventStore()
    _rich(store)
    assert not is_cold_start(store, "p1", AS_OF)
    assert issue_probe(store, "p1", "dossier", FakeClient([]), AS_OF) is None


def test_freeze_rubric_deterministic_and_sensitive():
    a = [RubricItem(criterion="x", max_points=5)]
    b = [RubricItem(criterion="x", max_points=6)]
    assert freeze_rubric(a) == freeze_rubric(list(a))
    assert freeze_rubric(a) != freeze_rubric(b)


def test_probe_narrows_interval_after_passing_submission():
    store = InMemoryEventStore()
    _thin(store)
    before = project_founder_score(store, "p1", AS_OF)

    probe = issue_probe(store, "p1", "dossier", FakeClient([SPEC]), AS_OF)
    assert probe is not None and probe.rubric_hash

    grade = submit_probe(store, probe, "here is my repo", FakeClient([GRADE_PASS]), AS_OF)
    assert grade.passed

    after = project_founder_score(store, "p1", AS_OF)
    assert after.confidence > before.confidence  # wide -> narrowed by the new T1 artefact


def test_submit_is_idempotent():
    """M1 regression: re-submitting grades once and emits no second evidence event."""
    store = InMemoryEventStore()
    _thin(store)
    probe = issue_probe(store, "p1", "dossier", FakeClient([SPEC]), AS_OF)
    submit_probe(store, probe, "artefact", FakeClient([GRADE_PASS]), AS_OF)
    grader_events = lambda: sum(e.source == "probe_grader" for e in store.all_events())
    first = grader_events()

    again = submit_probe(store, probe, "artefact", FakeClient([]), AS_OF)  # no LLM call on repeat
    assert again.passed
    assert grader_events() == first == 1


def test_tampered_rubric_is_refused():
    store = InMemoryEventStore()
    _thin(store)
    probe = issue_probe(store, "p1", "dossier", FakeClient([SPEC]), AS_OF)
    probe.spec.rubric.append(RubricItem(criterion="sneaky", max_points=100))  # after freeze
    with pytest.raises(ValueError):
        submit_probe(store, probe, "artefact", FakeClient([]), AS_OF)
