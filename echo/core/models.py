"""Frozen cross-boundary contracts (subset needed for the M1 scoring slice).

The full model set from impl.md §Core contracts lands in Phase 0; these are the
ones the founder-core path touches. Every score type carries its interval by
construction so a bare point estimate is unrepresentable.
"""

from uuid import UUID

from pydantic import BaseModel, Field, model_validator

from echo.core.enums import (
    AssertedBy,
    Axis,
    ClaimType,
    DecisionAction,
    ProbeKind,
    Rating,
    Tier,
    Trend,
    Verdict,
    VerificationState,
)


class ScoringEvidence(BaseModel):
    """The minimal, pure scoring input row.

    `age_days` is passed in (not computed from now()) so the scorer stays a pure,
    deterministic function — the whole reason scores are reproducible/auditable.
    """

    signal_type: str
    tier: Tier
    independence_group: str
    age_days: float = Field(ge=0)


class FounderScore(BaseModel):
    """Person-level, always paired with an interval. No bare point estimate exists.

    Four components reported separately; `headline` is for sorting only and the UI
    must show it beside the four components.
    """

    shipping: float = Field(ge=0, le=100)
    depth: float = Field(ge=0, le=100)
    pull: float = Field(ge=0, le=100)
    trajectory: float = Field(ge=0, le=100)
    headline: float = Field(ge=0, le=100)
    interval_lo: float = Field(ge=0, le=100)
    interval_hi: float = Field(ge=0, le=100)
    confidence: float = Field(ge=0, le=1)

    @model_validator(mode="after")
    def _interval_brackets_headline(self):
        assert (
            self.interval_lo <= self.headline <= self.interval_hi
        ), "headline must lie within its interval"
        return self


class EvidenceRef(BaseModel):
    evidence_id: UUID
    tier: Tier
    locator: dict | None = None


class Claim(BaseModel):
    id: UUID
    claim_type: ClaimType
    text: str = Field(min_length=3, max_length=400)
    asserted_by: AssertedBy
    falsifiable: bool
    evidence: list[EvidenceRef] = []
    contradicted_by: list[EvidenceRef] = []
    verification_state: VerificationState
    trust_score: float | None = Field(default=None, ge=0, le=1)

    @model_validator(mode="after")
    def _trust_null_iff_unverifiable(self):
        if self.verification_state == VerificationState.unverifiable:
            assert self.trust_score is None, "unverifiable claims must have null trust, not 0"
        return self


# ── M2: the non-collapsible decision contracts ──────────────────────────────


class Driver(BaseModel):
    """A single reason (for a score) that points back at evidence."""

    text: str = Field(min_length=1, max_length=240)
    evidence_refs: list[EvidenceRef] = []


class AxisScore(BaseModel):
    """One of three independent axes. Founder carries a numeric `score`; Market a
    `rating`; Idea-vs-Market a `verdict`. They are never merged into one number."""

    axis: Axis
    score: float | None = Field(default=None, ge=0, le=100)
    rating: Rating | None = None
    verdict: Verdict | None = None
    confidence: float = Field(ge=0, le=1)
    trend: Trend
    drivers: list[Driver] = Field(default_factory=list, max_length=3)
    risks: list[Driver] = Field(default_factory=list, max_length=3)


class ScreeningResult(BaseModel):
    """The triple. Deliberately no `overall` field and no averaging helper —
    collapse is forbidden at the type level (impl.md §Core contracts)."""

    founder: AxisScore
    market: AxisScore
    idea_vs_market: AxisScore


class Decision(BaseModel):
    action: DecisionAction
    rule_id: str
    label: str
    side_effect: str | None = None


# Reasoner outputs — qualitative only (no LLM writes a number). Consumed by ThreeAxisScorer.
class FounderReasoning(BaseModel):
    drivers: list[Driver] = Field(default_factory=list, max_length=3)
    risks: list[Driver] = Field(default_factory=list, max_length=3)


class MarketReasoning(BaseModel):
    rating: Rating
    tam_assumption_stated: bool
    confidence: float = Field(ge=0, le=1)
    drivers: list[Driver] = Field(default_factory=list, max_length=3)
    risks: list[Driver] = Field(default_factory=list, max_length=3)


class IdeaReasoning(BaseModel):
    verdict: Verdict
    pivot_thesis: str | None = None
    confidence: float = Field(ge=0, le=1)
    drivers: list[Driver] = Field(default_factory=list, max_length=3)
    risks: list[Driver] = Field(default_factory=list, max_length=3)


# Validator, Memo, Adversary outputs.
class Contradiction(BaseModel):
    claim_a: int  # index into the claim list
    claim_b: int
    rationale: str = Field(min_length=1)


class ValidatorReport(BaseModel):
    contradictions: list[Contradiction] = []


class MemoSection(BaseModel):
    title: str
    body: str
    evidence_refs: list[EvidenceRef] = []


class MemoDoc(BaseModel):
    sections: list[MemoSection]
    gaps: list[str] = []
    matched_rule_id: str | None = None  # which DecisionPolicy rule fired — memo explains itself


class FalsifyingCondition(BaseModel):
    condition: str = Field(min_length=1)
    evidence_that_would_settle: str = Field(min_length=1)


class BearCase(BaseModel):
    conditions: list[FalsifyingCondition] = Field(default_factory=list, max_length=3)


# ── M4: cold-start probes ───────────────────────────────────────────────────


class RubricItem(BaseModel):
    criterion: str = Field(min_length=1)
    max_points: int = Field(ge=1, le=100)


class ProbeSpec(BaseModel):
    kind: ProbeKind
    prompt: str = Field(min_length=1)
    expected_artefact: str
    time_box_minutes: int = Field(ge=30, le=60)
    rubric: list[RubricItem] = Field(min_length=1)
    anti_llm_controls: list[str] = []  # tie the task to the founder's own lived context


class RubricScore(BaseModel):
    criterion: str
    points: int = Field(ge=0)
    rationale: str


class ProbeGradeRaw(BaseModel):
    """The grader's LLM output — points per criterion only. Totals/pass are computed
    deterministically so the model never decides the outcome."""

    scores: list[RubricScore]


class ProbeGrade(BaseModel):
    scores: list[RubricScore]
    total: int
    max_total: int
    passed: bool


class Probe(BaseModel):
    id: str
    person_id: str
    token: str  # unauthenticated founder-facing submission link
    kind: ProbeKind
    spec: ProbeSpec
    rubric_hash: str  # rubric frozen + hashed at issue time; checked at grade time
    grade: ProbeGrade | None = None


# ── M5: search, telemetry, trace ────────────────────────────────────────────


class ConstraintSet(BaseModel):
    """A compound NL query decomposed into structured constraints (UC-5)."""

    geo: str | None = None
    min_founder_score: float | None = Field(default=None, ge=0, le=100)
    channels: list[str] = []
    sectors: list[str] = []


class TraceStep(BaseModel):
    step_no: int
    task_id: str
    model: str
    prompt_version: str
    input_hash: str
    conclusion: str
    evidence_refs: list[str] = []
