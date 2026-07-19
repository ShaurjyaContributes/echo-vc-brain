"""FounderScorer — the founder's core. Pure function over evidence rows.

No IO, no LLM, no now(): same rows -> identical output. This is what makes the
number reproducible, unit-testable, and auditable (impl.md §Scoring engines).

Mass model (impl.md §FounderScorer), with one deliberate refinement:

    recency(e)   = 0.5 ** (age_days / HALF_LIFE_DAYS)
    mass(e)      = base_weight[type] * tier_weight[tier] * recency
    component(c) = 100 * (1 - exp(-M_c / SATURATION))   * compound_bonus(c)

Refinement (tier over volume, both within AND across groups): a component's mass
is its *best* independence-group's mass plus a diminishing log-corroboration term
for the additional independent groups — mirroring the TrustScorer. Naive summation
(within OR across groups) lets a pile of self-asserted T0 signals outweigh one
institutionally-verified T3 artefact — the exact volume-bias M1 forbids. Here tier
leads (best group sets the ceiling) and breadth is a bounded bonus, so one T3 beats
any realistic pile of T0, while genuine independent corroboration still helps.
This corroboration term also *is* the compound signal (>=2 groups on one
component), so there is no separate compound multiplier to maintain.
"""

import math
from collections import defaultdict

from echo.core.enums import Component, Tier
from echo.core.models import FounderScore, ScoringEvidence
from echo.scoring.allowlist import base_weight, component_of

HALF_LIFE_DAYS = 548.0  # ~18 months
SATURATION = 3.0
CORROB_COEF = 0.05  # weight of the cross-group corroboration term; small so tier dominates
CORROB_CAP = 0.60  # corroboration can never run away and out-vote evidence tier
TIER_WEIGHT: dict[Tier, float] = {Tier.T0: 0.15, Tier.T1: 0.75, Tier.T2: 1.00, Tier.T3: 1.10}

# Headline weights — for sorting only; the four components are the real output.
# ponytail: reasonable defaults, tune against outcomes when C6 yield data exists.
COMPONENT_WEIGHTS: dict[Component, float] = {
    Component.shipping: 0.30,
    Component.depth: 0.25,
    Component.pull: 0.25,
    Component.trajectory: 0.20,
}

_SCORED = (Component.shipping, Component.depth, Component.pull)


def _recency(age_days: float) -> float:
    return 0.5 ** (age_days / HALF_LIFE_DAYS)


def _item_mass(e: ScoringEvidence) -> float:
    return base_weight(e.signal_type) * TIER_WEIGHT[e.tier] * _recency(e.age_days)


def _component_masses(
    evidence: list[ScoringEvidence],
) -> tuple[dict[Component, float], dict[Component, set[str]]]:
    """Mass = best group's mass + bounded log-corroboration for extra independent groups.

    Returns (mass_by_component, groups_by_component). Tier-dominated: the best group
    sets the ceiling so no volume of lower-tier evidence overtakes a single higher tier.
    """
    best: dict[str, dict[Component, float]] = defaultdict(lambda: defaultdict(float))
    for e in evidence:
        c = component_of(e.signal_type)
        m = _item_mass(e)
        if m > best[e.independence_group][c]:
            best[e.independence_group][c] = m

    per_group: dict[Component, list[float]] = defaultdict(list)
    groups: dict[Component, set[str]] = defaultdict(set)
    for group, comps in best.items():
        for c, m in comps.items():
            per_group[c].append(m)
            groups[c].add(group)

    masses: dict[Component, float] = defaultdict(float)
    for c, group_masses in per_group.items():
        extra_groups = len(group_masses) - 1
        corrob = min(CORROB_CAP, CORROB_COEF * math.log2(1 + extra_groups))
        masses[c] = max(group_masses) + corrob
    return masses, groups


def _trajectory(evidence: list[ScoringEvidence]) -> float:
    """Normalized recent-vs-older slope of scored mass over 0-90 / 180-360 day windows.

    ponytail: simple two-window slope through tanh. The event-log-backed 90/180/360
    projection replaces this once C4 lands; the shape (recent > old => >50) is the contract.
    """
    if not evidence:
        return 0.0  # no evidence => no momentum, not a coin-flip 50

    def window_mass(lo: float, hi: float) -> float:
        seg = [e for e in evidence if lo <= e.age_days < hi]
        masses, _ = _component_masses(seg)
        return sum(masses[c] for c in _SCORED)

    recent = window_mass(0, 90)
    old = window_mass(180, 360)
    return max(0.0, min(100.0, 50 + 25 * math.tanh(recent - old)))


def evidence_mass(evidence: list[ScoringEvidence]) -> float:
    """Total effective evidence mass across the scored components — the cold-start gauge."""
    masses, _ = _component_masses(evidence)
    return sum(masses[c] for c in _SCORED)


def score_founder(evidence: list[ScoringEvidence]) -> FounderScore:
    masses, _ = _component_masses(evidence)

    components: dict[Component, float] = {}
    for c in _SCORED:
        components[c] = 100 * (1 - math.exp(-masses[c] / SATURATION))
    components[Component.trajectory] = _trajectory(evidence)

    headline = sum(COMPONENT_WEIGHTS[c] * components[c] for c in Component)

    m_eff = sum(masses[c] for c in _SCORED)
    diversity = len({e.independence_group for e in evidence})
    half_width = max(5.0, min(40.0, 40 * math.exp(-m_eff / 3) + 8 * math.exp(-diversity)))

    return FounderScore(
        shipping=components[Component.shipping],
        depth=components[Component.depth],
        pull=components[Component.pull],
        trajectory=components[Component.trajectory],
        headline=headline,
        interval_lo=max(0.0, headline - half_width),
        interval_hi=min(100.0, headline + half_width),
        confidence=max(0.0, 1 - half_width / 50),
    )
