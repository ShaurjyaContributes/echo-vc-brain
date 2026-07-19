"""Python mirror of the Postgres native enums (impl.md §Database conventions).

One StrEnum per PG enum, 1:1. Kept in one file so the DB migration and the app
share a single source of truth for the allowed values.
"""

from enum import StrEnum


class Tier(StrEnum):
    T0 = "T0"  # self-asserted, uncorroborated
    T1 = "T1"  # artefact-verifiable (deployed product, repo, probe output)
    T2 = "T2"  # third-party observable (HN points, cohort listing, citations)
    T3 = "T3"  # institutionally verified (registry, audited, direct reference)


class Component(StrEnum):
    shipping = "shipping"
    depth = "depth"
    pull = "pull"
    trajectory = "trajectory"


class ClaimType(StrEnum):
    traction = "traction"
    revenue = "revenue"
    team_background = "team_background"
    market_size = "market_size"
    technical = "technical"
    partnership = "partnership"
    funding = "funding"
    other = "other"


class VerificationState(StrEnum):
    unverified = "unverified"
    corroborated = "corroborated"
    contradicted = "contradicted"
    unverifiable = "unverifiable"


class AssertedBy(StrEnum):
    founder_deck = "founder_deck"
    founder_form = "founder_form"
    third_party = "third_party"
    echo_inferred = "echo_inferred"


class Axis(StrEnum):
    founder = "founder"
    market = "market"
    idea_vs_market = "idea_vs_market"


class Rating(StrEnum):
    bullish = "bullish"
    neutral = "neutral"
    bear = "bear"


class Verdict(StrEnum):
    survives = "survives"
    pivot_viable = "pivot_viable"
    dead = "dead"


class Trend(StrEnum):
    improving = "improving"
    stable = "stable"
    declining = "declining"


class DecisionAction(StrEnum):
    fund = "fund"
    pass_and_retain = "pass_and_retain"
    probe = "probe"
    pass_ = "pass"  # 'pass' is a Python keyword; value is still "pass"


class ProbeKind(StrEnum):
    scoping_memo = "scoping_memo"
    build_task = "build_task"
    domain_questions = "domain_questions"
    async_interview = "async_interview"
