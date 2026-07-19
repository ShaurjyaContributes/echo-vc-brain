"""M2 screening pipeline: validate -> reason 3 axes -> score triple -> decide -> memo -> bear.

ponytail: a straight sequential compose. Real SLA budgets / degradation / SSE are the
orchestration workstream (P-E); this proves the decision spine. LLM calls happen in a
fixed order (validator, founder, market, idea, memo, adversary) — the order tests script.
"""

from dataclasses import dataclass

from echo.agents.axis_reasoners import reason_founder, reason_idea, reason_market
from echo.agents.memo import adversary, compose_memo
from echo.agents.validator import validate_internal
from echo.core.models import (
    BearCase,
    Decision,
    FounderScore,
    MemoDoc,
    ScreeningResult,
    ValidatorReport,
)
from echo.llm.client import LLMClient
from echo.scoring.axes import build_screening_result
from echo.scoring.decision import decide


@dataclass
class ScreeningOutcome:
    validator: ValidatorReport
    screening: ScreeningResult
    decision: Decision
    memo: MemoDoc
    bear: BearCase


def run_screening(
    claim_texts: list[str], founder_score: FounderScore, client: LLMClient
) -> ScreeningOutcome:
    dossier = "\n".join(f"- {t}" for t in claim_texts)

    validator = validate_internal(claim_texts, client)
    founder_r = reason_founder(dossier, client)
    market_r = reason_market(dossier, client)
    idea_r = reason_idea(dossier, client)

    screening = build_screening_result(founder_score, founder_r, market_r, idea_r)
    decision = decide(screening)

    memo = compose_memo(dossier, client)
    memo.matched_rule_id = decision.rule_id  # the memo explains which rule fired
    bear = adversary("\n".join(s.body for s in memo.sections), client)

    # ponytail: decision.side_effect (e.g. "watchlist.add") is surfaced as intent on the
    # Decision, but dispatching it (add Person to watchlist + re-alert on next venture)
    # needs the persistent Person + event log — lands with identity/memory (M3), not here.

    return ScreeningOutcome(
        validator=validator, screening=screening, decision=decision, memo=memo, bear=bear
    )
