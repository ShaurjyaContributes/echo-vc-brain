"""Adversarial checks on the founder's core. Each test names the acceptance
invariant (impl.md §Acceptance checklist › Scoring) it tries to break."""

from echo.core.enums import Tier
from echo.core.models import ScoringEvidence
from echo.scoring.founder import score_founder


def ev(signal_type, tier, group="g", age=0.0):
    return ScoringEvidence(
        signal_type=signal_type, tier=tier, independence_group=group, age_days=age
    )


def test_pure_function_same_input_identical_output():
    e = [ev("deployed_product", Tier.T1, "a"), ev("paper_first_author", Tier.T2, "b")]
    assert score_founder(e).model_dump() == score_founder(list(e)).model_dump()


def test_one_t1_outweighs_200_t0_same_group():
    """M1 doctrine: best evidence beats volume. 200 same-repo commits < one T1 artefact."""
    t1 = score_founder([ev("deployed_product", Tier.T1, "solo")])
    t0 = score_founder([ev("deployed_product", Tier.T0, "solo") for _ in range(200)])
    assert t1.shipping > t0.shipping


def test_t3_beats_t0_volume_even_across_distinct_groups():
    """Regression for critic B1: 200 self-asserted T0 signals in 200 distinct groups
    must still lose to one institutionally-verified T3 artefact. Tier over volume."""
    t3 = score_founder([ev("deployed_product", Tier.T3, "solo")])
    t0_spam = score_founder([ev("deployed_product", Tier.T0, f"g{i}") for i in range(200)])
    assert t3.shipping > t0_spam.shipping


def test_empty_evidence_zero_trajectory():
    """Regression for critic M1: no evidence => no momentum, not a coin-flip 50."""
    assert score_founder([]).trajectory == 0.0


def test_thin_evidence_wider_interval():
    thin = score_founder([ev("deployed_product", Tier.T0, "a")])
    rich = score_founder(
        [
            ev("deployed_product", Tier.T1, "a"),
            ev("paper_first_author", Tier.T3, "b"),
            ev("team_formation", Tier.T2, "c"),
            ev("launch", Tier.T2, "d"),
        ]
    )
    assert (thin.interval_hi - thin.interval_lo) > (rich.interval_hi - rich.interval_lo)


def test_program_cohort_moves_score():
    """The non-credential leg is wired: a selective-program membership changes the score."""
    without = score_founder([ev("deployed_product", Tier.T1, "a")])
    with_prog = score_founder(
        [ev("deployed_product", Tier.T1, "a"), ev("selective_program_membership", Tier.T2, "lab")]
    )
    assert with_prog.pull > without.pull


def test_compound_two_groups_same_component():
    one = score_founder([ev("team_formation", Tier.T2, "a")])
    two = score_founder(
        [ev("team_formation", Tier.T2, "a"), ev("credible_follower", Tier.T2, "b")]
    )
    assert two.pull > one.pull


def test_interval_always_brackets_headline():
    s = score_founder([ev("deployed_product", Tier.T1, "a")])
    assert s.interval_lo <= s.headline <= s.interval_hi


def test_recency_decay():
    fresh = score_founder([ev("deployed_product", Tier.T1, "a", age=0)])
    stale = score_founder([ev("deployed_product", Tier.T1, "a", age=1096)])  # ~3y
    assert fresh.shipping > stale.shipping


def test_empty_evidence_low_confidence():
    s = score_founder([])
    assert s.confidence < 0.3  # unknown person => wide interval
