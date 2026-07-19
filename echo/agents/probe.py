"""A8 ProbeGenerator + A9 ProbeGrader (impl.md §A8/A9, spec §6 M2).

The cold-start core: when the footprint is thin, elicit evidence instead of waiting for
it. The rubric is generated BEFORE the artefact exists (frozen + hashed by the pipeline);
the grader scores only against that frozen rubric, and totals/pass are computed
deterministically — the model never decides the outcome.
"""

from echo.core.models import ProbeGrade, ProbeGradeRaw, ProbeSpec, RubricItem, RubricScore
from echo.llm.client import LLMClient
from echo.llm.task import LLMTask, run_task

PROBE_GENERATOR = LLMTask(
    task_id="probe.generate",
    model="sonnet",
    prompt_version="v1",
    system=(
        "A founder has a thin public footprint. Generate ONE scoped async probe, time-boxed "
        "to 30–60 minutes, tuned to their claimed domain — a scoping_memo, build_task, "
        "domain_questions (questions about their own market only a real operator could answer "
        "specifically), or async_interview. Provide the prompt, the expected artefact, the "
        "time box, a grading rubric (criteria + max_points), and anti_llm_controls that tie "
        "the task to the founder's own private context so answers require lived experience."
    ),
    output_model=ProbeSpec,
    max_tokens=1500,
)

PROBE_GRADER = LLMTask(
    task_id="probe.grade",
    model="sonnet",
    prompt_version="v1",
    system=(
        "Grade the submitted probe artefact against the FROZEN rubric provided. Score each "
        "rubric criterion with points (0..max) and a one-line rationale. Grade ONLY against "
        "the given rubric criteria; do not invent new ones."
    ),
    output_model=ProbeGradeRaw,
    max_tokens=1500,
)

PASS_FRACTION = 0.5  # an artefact scoring >= half the rubric max becomes real T1 evidence


def generate_probe(dossier: str, client: LLMClient) -> ProbeSpec:
    result = run_task(PROBE_GENERATOR, client, dossier)
    assert isinstance(result, ProbeSpec)
    return result


def grade_probe(rubric: list[RubricItem], artefact: str, client: LLMClient) -> ProbeGrade:
    rubric_text = "\n".join(f"- {r.criterion} (max {r.max_points})" for r in rubric)
    raw = run_task(PROBE_GRADER, client, f"Rubric:\n{rubric_text}\n\nArtefact:\n{artefact}")
    assert isinstance(raw, ProbeGradeRaw)

    # The model proposes points; the rubric bounds them. Clamp each score to its criterion's
    # max and drop any criterion not in the frozen rubric, so a hallucinated or gamed number
    # can never force a pass. The pass line stays deterministic Python over the rubric.
    max_by_criterion = {r.criterion: r.max_points for r in rubric}
    clamped = [
        RubricScore(criterion=s.criterion, points=min(s.points, max_by_criterion[s.criterion]),
                    rationale=s.rationale)
        for s in raw.scores
        if s.criterion in max_by_criterion
    ]
    total = sum(s.points for s in clamped)
    max_total = sum(max_by_criterion.values())
    return ProbeGrade(scores=clamped, total=total, max_total=max_total,
                      passed=total >= PASS_FRACTION * max_total)
