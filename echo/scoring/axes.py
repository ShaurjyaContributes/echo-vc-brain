"""ThreeAxisScorer (impl.md §ThreeAxisScorer). Pure: combines the FounderScore and the
three reasoner outputs into the AxisScore triple. No LLM, no IO, no averaging.

- Founder axis: numeric score = FounderScore headline (its one main input), trend from trajectory.
- Market axis: rating from the reasoner; an unstated TAM assumption caps confidence at 0.4.
- Idea axis: verdict from the reasoner; `pivot_viable` requires a named pivot or it downgrades to `dead`.
"""

from echo.core.enums import Axis, Trend, Verdict
from echo.core.models import (
    AxisScore,
    FounderReasoning,
    FounderScore,
    IdeaReasoning,
    MarketReasoning,
    ScreeningResult,
)

TAM_UNSTATED_CONFIDENCE_CAP = 0.4


def _founder_trend(trajectory: float) -> Trend:
    if trajectory > 55:
        return Trend.improving
    if trajectory < 45:
        return Trend.declining
    return Trend.stable


def build_screening_result(
    founder_score: FounderScore,
    founder: FounderReasoning,
    market: MarketReasoning,
    idea: IdeaReasoning,
) -> ScreeningResult:
    founder_axis = AxisScore(
        axis=Axis.founder,
        score=founder_score.headline,
        confidence=founder_score.confidence,
        trend=_founder_trend(founder_score.trajectory),
        drivers=founder.drivers[:3],
        risks=founder.risks[:3],
    )

    market_conf = (
        market.confidence
        if market.tam_assumption_stated
        else min(market.confidence, TAM_UNSTATED_CONFIDENCE_CAP)
    )
    market_axis = AxisScore(
        axis=Axis.market,
        rating=market.rating,
        confidence=market_conf,
        trend=Trend.stable,
        drivers=market.drivers[:3],
        risks=market.risks[:3],
    )

    verdict = idea.verdict
    if verdict == Verdict.pivot_viable and not (idea.pivot_thesis or "").strip():
        verdict = Verdict.dead  # a pivot claim with no named pivot is not viable
    idea_axis = AxisScore(
        axis=Axis.idea_vs_market,
        verdict=verdict,
        confidence=idea.confidence,
        trend=Trend.stable,
        drivers=idea.drivers[:3],
        risks=idea.risks[:3],
    )

    return ScreeningResult(founder=founder_axis, market=market_axis, idea_vs_market=idea_axis)
