"""DecisionPolicy — the thing that replaces averaging (impl.md §DecisionPolicy).

Rules are data, evaluated in order, first match wins. The matched rule id is written
onto the result so every decision is explainable as "rule R3 fired on these three axis
values." Reads the three axes separately — never a merged number.
"""

from collections.abc import Callable

from echo.core.enums import DecisionAction, Rating, Verdict
from echo.core.errors import AxisCollapseAttempted, ScoringError
from echo.core.models import Decision, ScreeningResult

# The real anti-collapse guard is type-level: the triple must never grow a way to become
# one number. This names the affordances that would constitute a collapse.
_COLLAPSE_AFFORDANCES = frozenset({"overall", "mean", "average", "avg", "combined", "combined_score"})


def forbid_axis_collapse(result_cls: type[ScreeningResult] = ScreeningResult) -> None:
    """Raise AxisCollapseAttempted if ScreeningResult ever grows a single-number affordance
    (an `overall`/`mean`/… field). This is the guard-with-a-test the spec names (impl.md §Error model)."""
    names = set(result_cls.model_fields) | {n for n in dir(result_cls) if not n.startswith("_")}
    collapse = names & _COLLAPSE_AFFORDANCES
    if collapse:
        raise AxisCollapseAttempted(f"ScreeningResult exposes a collapse affordance: {sorted(collapse)}")

FUND_THRESHOLD = 70.0  # ponytail: config-stamped constant; moves to thesis config when C7 lands

# (rule_id, predicate(founder_score, market_rating, idea_verdict), action, label, side_effect)
_Rule = tuple[str, Callable[[float, Rating, Verdict], bool], DecisionAction, str, str | None]

RULES: list[_Rule] = [
    ("R1", lambda f, m, i: f >= FUND_THRESHOLD and m == Rating.bullish and i == Verdict.survives,
     DecisionAction.fund, "Conviction case", None),
    ("R2", lambda f, m, i: f >= FUND_THRESHOLD and m == Rating.bullish and i == Verdict.pivot_viable,
     DecisionAction.fund, "Back the team, pivot thesis in memo", None),
    ("R3", lambda f, m, i: f >= FUND_THRESHOLD and m == Rating.bear,
     DecisionAction.pass_and_retain, "Wrong market. Alert on this person's next venture.", "watchlist.add"),
    ("R4", lambda f, m, i: f < FUND_THRESHOLD and m == Rating.bullish and i == Verdict.survives,
     DecisionAction.probe, "Is the team the constraint?", None),
]


def decide(result: ScreeningResult) -> Decision:
    founder = result.founder.score
    if founder is None:
        raise ScoringError("founder axis has no numeric score to evaluate the policy against")
    market = result.market.rating
    idea = result.idea_vs_market.verdict

    for rule_id, predicate, action, label, side_effect in RULES:
        if predicate(founder, market, idea):
            return Decision(action=action, rule_id=rule_id, label=label, side_effect=side_effect)

    return Decision(action=DecisionAction.pass_, rule_id="R_default", label="Pass")
