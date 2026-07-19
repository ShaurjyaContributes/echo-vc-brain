"""A5–A7 axis reasoners (impl.md §Agent catalogue). Sonnet. Each returns qualitative
drivers/risks/ratings/verdicts — NEVER a number. ThreeAxisScorer turns these into axes.
"""

from echo.core.models import FounderReasoning, IdeaReasoning, MarketReasoning
from echo.llm.client import LLMClient
from echo.llm.task import LLMTask, run_task

FOUNDER_REASONER = LLMTask(
    task_id="axis.founder_reason",
    model="sonnet",
    prompt_version="v1",
    system=(
        "Assess the founding team from the dossier. Return up to 3 drivers and up to 3 "
        "risks for the FOUNDER axis, each citing the claim it rests on. Do NOT output a "
        "score — only the qualitative drivers and risks."
    ),
    output_model=FounderReasoning,
    max_tokens=1024,
)

MARKET_REASONER = LLMTask(
    task_id="axis.market_reason",
    model="sonnet",
    prompt_version="v1",
    system=(
        "Assess the market. Return a rating (bullish/neutral/bear), whether the TAM "
        "assumption is explicitly stated (tam_assumption_stated), a confidence in [0,1], "
        "and up to 3 drivers and risks. If the TAM is asserted without a stated assumption, "
        "set tam_assumption_stated=false."
    ),
    output_model=MarketReasoning,
    max_tokens=1024,
)

IDEA_REASONER = LLMTask(
    task_id="axis.idea_reason",
    model="sonnet",
    prompt_version="v1",
    system=(
        "Judge idea-vs-market fit. Return a verdict: 'survives' if the wedge holds as-is, "
        "'pivot_viable' if the team could pivot (you MUST name the pivot in pivot_thesis), "
        "or 'dead'. Include confidence in [0,1] and up to 3 drivers and risks."
    ),
    output_model=IdeaReasoning,
    max_tokens=1024,
)


def reason_founder(dossier: str, client: LLMClient) -> FounderReasoning:
    return run_task(FOUNDER_REASONER, client, dossier)  # type: ignore[return-value]


def reason_market(dossier: str, client: LLMClient) -> MarketReasoning:
    return run_task(MARKET_REASONER, client, dossier)  # type: ignore[return-value]


def reason_idea(dossier: str, client: LLMClient) -> IdeaReasoning:
    return run_task(IDEA_REASONER, client, dossier)  # type: ignore[return-value]
