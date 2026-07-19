"""Probe agents via fake client: generation + deterministic grade computation."""

from echo.agents.probe import generate_probe, grade_probe
from echo.core.enums import ProbeKind
from echo.core.models import RubricItem
from echo.llm.client import FakeClient

SPEC = {
    "kind": "build_task", "prompt": "ship X", "expected_artefact": "repo",
    "time_box_minutes": 45,
    "rubric": [{"criterion": "works", "max_points": 10}], "anti_llm_controls": [],
}
RUBRIC = [RubricItem(criterion="works", max_points=10), RubricItem(criterion="clean", max_points=5)]


def test_generate_probe_returns_spec_in_timebox():
    spec = generate_probe("dossier", FakeClient([SPEC]))
    assert spec.kind == ProbeKind.build_task
    assert 30 <= spec.time_box_minutes <= 60


def test_grade_pass_computed_not_modeled():
    grade = grade_probe(
        RUBRIC, "good",
        FakeClient([{"scores": [{"criterion": "works", "points": 8, "rationale": "x"},
                                {"criterion": "clean", "points": 4, "rationale": "y"}]}]),
    )
    assert (grade.total, grade.max_total, grade.passed) == (12, 15, True)


def test_grade_fail_below_half():
    grade = grade_probe(
        RUBRIC, "bad",
        FakeClient([{"scores": [{"criterion": "works", "points": 1, "rationale": "x"},
                                {"criterion": "clean", "points": 0, "rationale": "y"}]}]),
    )
    assert not grade.passed


def test_grade_clamps_points_to_criterion_max():
    """B1 regression: a hallucinated over-max score is clamped, not summed raw."""
    rubric = [RubricItem(criterion="works", max_points=10)]
    grade = grade_probe(rubric, "x", FakeClient([{"scores": [{"criterion": "works", "points": 9999, "rationale": "m"}]}]))
    assert grade.total == 10  # clamped to the criterion max


def test_grade_ignores_criteria_not_in_rubric():
    """B1 regression: an injected off-rubric criterion cannot inflate the total to a pass."""
    rubric = [RubricItem(criterion="works", max_points=10)]  # pass line = 5
    grade = grade_probe(
        rubric, "x",
        FakeClient([{"scores": [{"criterion": "works", "points": 2, "rationale": "m"},
                                {"criterion": "sneaky", "points": 100, "rationale": "inject"}]}]),
    )
    assert grade.total == 2 and not grade.passed
