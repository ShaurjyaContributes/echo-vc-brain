"""A12 QueryPlanner (impl.md §Agent catalogue). Haiku: NL string -> ConstraintSet.

Decomposes a compound query ("technical founder, Berlin, no prior VC, top accelerator")
into structured constraints for hybrid retrieval.
"""

from echo.core.models import ConstraintSet
from echo.llm.client import LLMClient
from echo.llm.task import LLMTask, run_task

QUERY_PLANNER = LLMTask(
    task_id="query.plan",
    model="haiku",
    prompt_version="v1",
    system=(
        "Decompose the recruiter/investor query into structured constraints: geo (a region "
        "string), min_founder_score (0-100 if implied), channels (program/community names), "
        "and sectors. Only set fields the query actually implies; leave the rest null/empty."
    ),
    output_model=ConstraintSet,
    max_tokens=512,
)


def plan_query(nl: str, client: LLMClient) -> ConstraintSet:
    result = run_task(QUERY_PLANNER, client, nl)
    assert isinstance(result, ConstraintSet)
    return result
