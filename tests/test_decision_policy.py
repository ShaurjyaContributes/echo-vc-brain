"""DecisionPolicy: the triple in, a labelled rule out. Never averages (impl.md §Acceptance)."""

import pytest

from echo.core.enums import Axis, DecisionAction, Rating, Trend, Verdict
from echo.core.errors import AxisCollapseAttempted, ScoringError
from echo.core.models import AxisScore, ScreeningResult
from echo.scoring.decision import decide, forbid_axis_collapse


def sr(founder: float | None, rating: Rating, verdict: Verdict) -> ScreeningResult:
    return ScreeningResult(
        founder=AxisScore(axis=Axis.founder, score=founder, confidence=0.5, trend=Trend.stable),
        market=AxisScore(axis=Axis.market, rating=rating, confidence=0.5, trend=Trend.stable),
        idea_vs_market=AxisScore(
            axis=Axis.idea_vs_market, verdict=verdict, confidence=0.5, trend=Trend.stable
        ),
    )


def test_r1_conviction_case():
    d = decide(sr(80, Rating.bullish, Verdict.survives))
    assert d.action == DecisionAction.fund and d.rule_id == "R1"


def test_r2_back_the_team():
    d = decide(sr(80, Rating.bullish, Verdict.pivot_viable))
    assert d.action == DecisionAction.fund and d.rule_id == "R2"


def test_r3_pass_and_retain_sets_watchlist():
    d = decide(sr(85, Rating.bear, Verdict.dead))
    assert d.action == DecisionAction.pass_and_retain and d.side_effect == "watchlist.add"


def test_r4_probe_when_team_may_be_constraint():
    d = decide(sr(50, Rating.bullish, Verdict.survives))
    assert d.action == DecisionAction.probe and d.rule_id == "R4"


def test_default_pass():
    d = decide(sr(50, Rating.bear, Verdict.dead))
    assert d.action == DecisionAction.pass_ and d.rule_id == "R_default"


def test_first_match_wins():
    # high founder + bullish + survives must fire R1, not fall through to R2/R4
    assert decide(sr(90, Rating.bullish, Verdict.survives)).rule_id == "R1"


def test_no_overall_field_on_result():
    assert "overall" not in ScreeningResult.model_fields


def test_forbid_axis_collapse_passes_today_but_catches_an_overall_field():
    forbid_axis_collapse()  # current type has no collapse affordance -> no raise

    class Collapsed(ScreeningResult):
        overall: float = 0.0

    with pytest.raises(AxisCollapseAttempted):
        forbid_axis_collapse(Collapsed)


def test_missing_founder_score_raises_scoring_error():
    with pytest.raises(ScoringError):
        decide(sr(None, Rating.bullish, Verdict.survives))
