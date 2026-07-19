"""A4 ValidatorAgent, phase 1 — internal consistency (impl.md §A4, stretch goal 2).

Runs on a context independent of the extractor: it sees only the claim texts, not the
extractor's reasoning. Catches "40 customers on slide 4 / 12 logos on slide 9". Sonnet.
"""

from echo.core.models import Contradiction, ValidatorReport  # noqa: F401 (Contradiction re-exported)
from echo.llm.client import LLMClient
from echo.llm.task import LLMTask, run_task

VALIDATOR = LLMTask(
    task_id="validator.internal_consistency",
    model="sonnet",
    prompt_version="v1",
    system=(
        "You are an independent diligence checker. You receive a numbered list of atomic "
        "claims extracted from one startup's pitch deck. Find pairs of claims that are "
        "mutually inconsistent (contradictory numbers, incompatible facts). Report each "
        "contradiction as the two claim indices and a one-line rationale. If there are no "
        "contradictions, return an empty list. Do not invent contradictions."
    ),
    output_model=ValidatorReport,
    max_tokens=1024,
)


def validate_internal(claim_texts: list[str], client: LLMClient) -> ValidatorReport:
    numbered = "\n".join(f"[{i}] {t}" for i, t in enumerate(claim_texts))
    result = run_task(VALIDATOR, client, f"Claims:\n{numbered}")
    assert isinstance(result, ValidatorReport)
    return result
