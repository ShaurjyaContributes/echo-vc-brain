"""TrustScorer — per claim, never per company (impl.md §TrustScorer).

    trust = clamp(0,1, (base + corrob - contra) * recency_factor)

`cannot_verify` returns None, never 0. Corroboration counts independent groups,
not evidence volume — three blogs quoting one press release count once.
"""

import math

from echo.core.enums import ClaimType, Tier

TRUST_BASE: dict[Tier, float] = {Tier.T0: 0.20, Tier.T1: 0.55, Tier.T2: 0.75, Tier.T3: 0.90}

# revenue decays fast, education never (impl.md).
HALF_LIFE: dict[ClaimType, float] = {
    ClaimType.revenue: 90.0,
    ClaimType.traction: 120.0,
    ClaimType.partnership: 365.0,
    ClaimType.team_background: math.inf,
    ClaimType.market_size: 540.0,
    ClaimType.technical: 365.0,
    ClaimType.funding: 365.0,
    ClaimType.other: 365.0,
}

_TIER_ORDER = list(Tier)  # T0 < T1 < T2 < T3


def score_trust(
    *,
    falsifiable: bool,
    supporting: list[tuple[Tier, str]],  # (tier, independence_group)
    contradicting_count: int,
    age_days: float,
    claim_type: ClaimType,
) -> float | None:
    if not falsifiable:
        return None  # unverifiable — null, never zero

    if supporting:
        best_tier = max((t for t, _ in supporting), key=_TIER_ORDER.index)
        base = TRUST_BASE[best_tier]
    else:
        base = 0.0

    groups = len({g for _, g in supporting})
    corrob = 0.10 * math.log2(1 + groups)
    # clamp count at 0: a malformed negative count must never *raise* trust past its tier base
    contra = min(0.45 * max(0, contradicting_count), 0.60)

    hl = HALF_LIFE[claim_type]
    recency = 1.0 if math.isinf(hl) else 0.5 ** (age_days / hl)

    return max(0.0, min(1.0, (base + corrob - contra) * recency))
