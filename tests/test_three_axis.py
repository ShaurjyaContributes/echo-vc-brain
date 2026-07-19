"""ThreeAxisScorer: combines FounderScore + reasoners into the triple, unmerged."""

from echo.core.enums import Rating, Trend, Verdict
from echo.core.models import FounderReasoning, FounderScore, IdeaReasoning, MarketReasoning
from echo.scoring.axes import build_screening_result


def fs(traj=50.0, headline=60.0, conf=0.5) -> FounderScore:
    return FounderScore(
        shipping=60, depth=60, pull=60, trajectory=traj,
        headline=headline, interval_lo=max(0.0, headline - 10), interval_hi=min(100.0, headline + 10),
        confidence=conf,
    )


def mr(rating=Rating.neutral, stated=True, conf=0.8) -> MarketReasoning:
    return MarketReasoning(rating=rating, tam_assumption_stated=stated, confidence=conf)


def ir(verdict=Verdict.survives, pivot=None, conf=0.7) -> IdeaReasoning:
    return IdeaReasoning(verdict=verdict, pivot_thesis=pivot, confidence=conf)


def test_founder_axis_score_is_founder_score_headline():
    r = build_screening_result(fs(headline=72), FounderReasoning(), mr(), ir())
    assert r.founder.score == 72


def test_unstated_tam_caps_market_confidence():
    r = build_screening_result(fs(), FounderReasoning(), mr(stated=False, conf=0.9), ir())
    assert r.market.confidence <= 0.4


def test_pivot_without_named_thesis_downgrades_to_dead():
    r = build_screening_result(fs(), FounderReasoning(), mr(), ir(Verdict.pivot_viable, pivot=None))
    assert r.idea_vs_market.verdict == Verdict.dead


def test_pivot_with_named_thesis_survives_as_pivot():
    r = build_screening_result(fs(), FounderReasoning(), mr(), ir(Verdict.pivot_viable, pivot="go vertical in fintech"))
    assert r.idea_vs_market.verdict == Verdict.pivot_viable


def test_founder_trend_from_trajectory():
    assert build_screening_result(fs(traj=70), FounderReasoning(), mr(), ir()).founder.trend == Trend.improving
    assert build_screening_result(fs(traj=30), FounderReasoning(), mr(), ir()).founder.trend == Trend.declining
