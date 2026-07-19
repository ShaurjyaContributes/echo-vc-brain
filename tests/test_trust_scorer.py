"""TrustScorer invariants (impl.md §Acceptance › unverifiable=None, independence-not-volume)."""

from echo.core.enums import ClaimType, Tier
from echo.scoring.trust import score_trust


def test_unverifiable_is_none_never_zero():
    assert (
        score_trust(
            falsifiable=False,
            supporting=[(Tier.T3, "a")],
            contradicting_count=0,
            age_days=0,
            claim_type=ClaimType.other,
        )
        is None
    )


def test_independence_groups_beat_echo_chamber():
    """Three blogs quoting one press release (one group) < three independent sources."""
    one_group = score_trust(
        falsifiable=True,
        supporting=[(Tier.T2, "pr")] * 3,
        contradicting_count=0,
        age_days=0,
        claim_type=ClaimType.partnership,
    )
    three_groups = score_trust(
        falsifiable=True,
        supporting=[(Tier.T2, "a"), (Tier.T2, "b"), (Tier.T2, "c")],
        contradicting_count=0,
        age_days=0,
        claim_type=ClaimType.partnership,
    )
    assert three_groups > one_group


def test_negative_contradiction_count_cannot_inflate():
    """Regression for critic B2: a malformed negative count must not raise trust."""
    base = score_trust(
        falsifiable=True,
        supporting=[(Tier.T0, "a")],
        contradicting_count=0,
        age_days=0,
        claim_type=ClaimType.other,
    )
    weird = score_trust(
        falsifiable=True,
        supporting=[(Tier.T0, "a")],
        contradicting_count=-5,
        age_days=0,
        claim_type=ClaimType.other,
    )
    assert weird == base


def test_contradiction_lowers_trust():
    clean = score_trust(
        falsifiable=True,
        supporting=[(Tier.T2, "a")],
        contradicting_count=0,
        age_days=0,
        claim_type=ClaimType.traction,
    )
    contested = score_trust(
        falsifiable=True,
        supporting=[(Tier.T2, "a")],
        contradicting_count=2,
        age_days=0,
        claim_type=ClaimType.traction,
    )
    assert contested < clean


def test_revenue_decays_team_background_does_not():
    old_revenue = score_trust(
        falsifiable=True,
        supporting=[(Tier.T2, "a")],
        contradicting_count=0,
        age_days=365,
        claim_type=ClaimType.revenue,
    )
    fresh_revenue = score_trust(
        falsifiable=True,
        supporting=[(Tier.T2, "a")],
        contradicting_count=0,
        age_days=0,
        claim_type=ClaimType.revenue,
    )
    assert old_revenue < fresh_revenue

    bg_now = score_trust(
        falsifiable=True,
        supporting=[(Tier.T3, "a")],
        contradicting_count=0,
        age_days=0,
        claim_type=ClaimType.team_background,
    )
    bg_old = score_trust(
        falsifiable=True,
        supporting=[(Tier.T3, "a")],
        contradicting_count=0,
        age_days=5000,
        claim_type=ClaimType.team_background,
    )
    assert bg_now == bg_old
