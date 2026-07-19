**ECHO (VC Brain) — MVP Implementation Plan**

**Core principles**

- **No LLM ever writes a score.** Models extract, classify, and explain. Scores are computed by deterministic Python from typed evidence rows. This makes every score reproducible, unit-testable, and auditable, and removes the single largest hallucination surface.
- **Memory is an append-only event log.** Nothing is updated in place. Every score is a *projection* over `event` at a point in time. "Trend not snapshot," "Founder Score never resets," and full traceability all fall out of this one decision.
- **Every assertion is a `Claim` and every `Claim` has `Evidence` or a state.** A claim with no evidence is `UNVERIFIABLE`, not `false` and not `trust=0`. Absent data is a first-class value, never a silent omission and never fabricated.
- **The `Person` is the primary entity, not the `Company`.** `FounderScore` attaches to `Person` and outlives any `Opportunity`. `AxisScore` attaches to `Opportunity`. `TrustScore` attaches to `Claim`. These three are never merged into one number.
- **Strong typing everywhere.** All node/agent/scorer configs are Pydantic v2 models. All LLM outputs are constrained by tool-use JSON schemas derived from Pydantic models. No free-form text enters the database except into fields that carry `evidence_refs`.
- **The three screening axes are never averaged.** They are stored, transported, and rendered as a triple. Collapse is forbidden at the type level: there is no `overall_score` column.
- **Credential-blindness.** No feature deriving from school name, university rank/region, employer or internship brand, or investor name may enter a score computation. Selective *program cohorts* (university innovation labs, entrepreneur programs, accelerators) **are** allowed — they are observable builder communities, not credentials, and enter the score only as a cohort-membership leg, never as the institution's name. Enforced by an explicit feature allowlist with a unit test.
- **Async-first.** All watchers, agents, and stages expose `async run(...)`. The orchestrator owns concurrency, rate limits, and retries. Components declare budgets; they do not manage their own parallelism.
- **Every stage transition is timestamped.** The 24-hour claim is a measured SLA with p50/p90 dashboards, not a slogan.

**Scope of MVP**

- **Data layer:** event log, entity tables, identity resolution, claim/evidence graph, sourcing graph, 3 live watchers (GitHub, Hacker News, arXiv) + 2 seeded (accelerator cohorts, hackathon rosters)
- **Intelligence layer:** deck extractor, footprint extractor, Validator agent, 3 axis reasoners, Founder Score, Trust Score, decision policy, Memo composer, Adversary, probe generator/grader, NL query planner
- **Experience layer:** 5 screens — Conviction Queue, Founder Profile, Memo View, Thesis Console, Cycle-Time Board
- **Orchestration:** stage machine with per-stage SLA budgets, retries, idempotency, SSE progress streaming
- **Out of scope (explicit):** portfolio monitoring, follow-on, fund ops, exit, LP reporting, cap-table modelling, e-signature, wire execution, multi-tenant billing

---

**System topology**

```
apps/web           Next.js 15 (App Router, TS)      ── SSE ──┐
                                                             │
services/api       FastAPI (async)  ─────────────────────────┤
services/worker    arq workers (watchers, stages, agents)    │
                                                             │
infra/postgres     Postgres 16 + pgvector   ◄────────────────┘
infra/redis        queues, rate limiters, SSE fan-out
infra/objects      S3/MinIO — decks, probe artefacts, raw snapshots
```

- Repo layout: `echo/` python package, `apps/web/` frontend, `migrations/` alembic, `evals/` golden sets.
- Import style: `from echo.watchers import GitHubWatcher`, `from echo.agents import ValidatorAgent`, `from echo.scoring import FounderScorer`.

| Concern | Choice | Rationale |
|---|---|---|
| Backend | Python 3.12, FastAPI, Pydantic v2, SQLAlchemy 2.0 (async), Alembic | Same type system for API, DB, agents, and configs |
| Queue/workers | Redis + `arq` | Async-native, matches async-first principle, no Celery prefork overhead |
| Database | Postgres 16 + `pgvector` + `ltree` | Relational integrity for the graph, vectors for semantic retrieval, one engine |
| Objects | S3-compatible (MinIO local) | Decks and raw snapshots are immutable blobs |
| Frontend | Next.js 15 App Router, TypeScript strict, TanStack Query, Tailwind, shadcn/ui, Recharts | Server components for the heavy read views, client islands for interaction |
| LLM | Anthropic Messages API, tool-use structured output | Haiku for extraction/classification, Sonnet for reasoning/composition |
| Embeddings | `voyage-3` (1024-d) into `pgvector` | Semantic leg of hybrid retrieval |

---

**Database (infra/postgres, migrations/)**

**Conventions**

- All ids are `uuid7` (time-ordered, index-friendly). Column name is always `id`.
- Every table has `created_at timestamptz not null default now()`.
- Mutable-looking columns (`founder_score`, `stage`) are **materialized projections**, refreshed from `event`, never the source of truth. Each carries `computed_at` and `computed_from_event_id`.
- Soft delete only: `redacted_at timestamptz` (privacy path). Rows are never physically deleted; blobs are.
- All enums are Postgres native enums, mirrored 1:1 by a Python `StrEnum` in `echo/core/enums.py`.

**`event` — the spine**

| Column | Type | Notes |
|---|---|---|
| `id` | uuid | uuid7, monotonic |
| `entity_type` | enum | `person \| opportunity \| claim \| channel \| probe \| memo` |
| `entity_id` | uuid | |
| `event_type` | text | e.g. `signal.observed`, `claim.corroborated`, `score.recomputed`, `stage.entered` |
| `payload` | jsonb | typed by `event_type`, validated against a Pydantic registry on write |
| `source` | text | watcher id, agent id, or `human:<user_id>` |
| `occurred_at` | timestamptz | when the thing happened in the world |
| `observed_at` | timestamptz | when ECHO learned it — the gap is itself a feature |

- Indexes: `(entity_type, entity_id, occurred_at)`, BRIN on `observed_at`, GIN on `payload`.
- Partitioned monthly by `observed_at`.
- **Write path is a single function**, `echo.core.events.emit(...)`. No other code may `INSERT INTO event`. Enforced by a lint rule and a DB role that only exposes the function.

**`person`**

| Column | Type | Notes |
|---|---|---|
| `id` | uuid | |
| `canonical_name` | text | |
| `primary_handle` | text | nullable |
| `geo` | text | ISO-ish region string, nullable |
| `founder_score` | jsonb | projection: `{shipping, depth, pull, trajectory, interval_lo, interval_hi, confidence}` |
| `score_computed_at` | timestamptz | |
| `first_seen_at` | timestamptz | |
| `embedding` | vector(1024) | bio/footprint embedding for semantic search |
| `redacted_at` | timestamptz | nullable |

**`person_alias`** — `(id, person_id, source enum, external_id text, url text, confidence float, resolved_by enum{auto,human}, created_at)`. Unique on `(source, external_id)`.

**`identity_merge`** — `(id, winner_person_id, loser_person_id, score float, features jsonb, decided_by, decided_at, reverted_at)`. Merges are **events**, and reversible; `loser_person_id` rows are tombstoned with `merged_into`, never deleted.

**`opportunity`** — `(id, person_ids uuid[], company_name, one_liner, sector, stage, geo, thesis_id, pipeline_stage enum, entered_stage_at, deck_object_key, source_channel_id, created_at)`.

- `pipeline_stage`: `sourced | screened | scoring | diligence | probing | memo | decision | funded | passed | parked`.
- **No `overall_score` column.** Deliberate. Axis scores live in `axis_score`.

**`axis_score`** — `(id, opportunity_id, axis enum{founder,market,idea_vs_market}, score numeric, rating enum{bullish,neutral,bear} nullable, verdict enum{survives,pivot_viable,dead} nullable, confidence numeric, trend enum{improving,stable,declining}, drivers jsonb, risks jsonb, computed_at, computed_from_event_id)`. Unique on `(opportunity_id, axis, computed_at)` — history is retained, never overwritten.

**`claim`**

| Column | Type | Notes |
|---|---|---|
| `id` | uuid | |
| `opportunity_id` / `person_id` | uuid | exactly one non-null (CHECK constraint) |
| `claim_type` | enum | `traction \| revenue \| team_background \| market_size \| technical \| partnership \| funding \| other` |
| `text` | text | normalized atomic assertion |
| `value_numeric` / `value_unit` / `value_asof` | | nullable, populated when quantitative |
| `asserted_by` | enum | `founder_deck \| founder_form \| third_party \| echo_inferred` |
| `locator` | jsonb | `{object_key, page, bbox, char_span}` — points at the exact artefact region |
| `verification_state` | enum | `unverified \| corroborated \| contradicted \| unverifiable` |
| `trust_score` | numeric | **nullable** — null when `unverifiable`, never 0 |
| `falsifiable` | bool | |
| `embedding` | vector(1024) | for dedupe and contradiction candidate retrieval |

**`evidence`** — `(id, source enum, source_tier enum{T0,T1,T2,T3}, url, object_key, snapshot_hash, excerpt, occurred_at, observed_at, independence_group text)`.

- `independence_group` is how "three blogs quoting one press release" is caught: evidence sharing a group counts once toward corroboration.
- `snapshot_hash` over the archived raw content — evidence is immutable and re-verifiable.

**`claim_evidence`** — `(claim_id, evidence_id, relation enum{supports,contradicts}, weight numeric, extracted_by)`. PK `(claim_id, evidence_id)`.

**`signal`** — `(id, watcher_id, external_id, kind, payload jsonb, person_id nullable, resolution_state enum{unresolved,resolved,ambiguous,discarded}, occurred_at, observed_at)`. Unique on `(watcher_id, external_id)` — this is the idempotency key for all ingestion.

**`channel`** — `(id, kind enum{repo_platform,community,program,publication,event,individual}, name, parent_channel_id, yield_stats jsonb, crawl_budget numeric)`.
**`person_channel`** — `(person_id, channel_id, first_seen_at, role)`. This bipartite table *is* the sourcing graph.

**`thesis`** — `(id, name, sectors text[], stages text[], geos text[], check_size numeric, ownership_target numeric, risk_appetite jsonb, hard_gates text[], weights jsonb, active bool)`.

**`probe`** — `(id, person_id, opportunity_id, kind enum{scoping_memo,build_task,domain_questions,async_interview}, spec jsonb, issued_at, due_at, submitted_at, artefact_object_key, grade jsonb, graded_by)`.

**`memo`** — `(id, opportunity_id, sections jsonb, gaps text[], adversarial jsonb, grounding_rate numeric, generated_at, model_version, prompt_version)`.

**`trace_step`** — `(id, run_id, parent_step_id, step_no, agent_id, inputs jsonb, tool_calls jsonb, conclusion text, evidence_refs uuid[], latency_ms, tokens_in, tokens_out, cost_usd)`. This table backs the Agentic Traceability stretch goal; the UI renders it as an expandable tree.

**`stage_timing`** — `(id, opportunity_id, stage, entered_at, exited_at, duration_ms, sla_ms, breached bool, breach_action)`. Backs the Cycle-Time Board.

**`outreach`** — `(id, person_id, channel, body, cited_evidence_id, sent_at, replied_at, converted_at)`. `cited_evidence_id` is **not nullable**: outreach that can't cite the specific artefact it's reacting to is spam and is rejected at write time.

**Retrieval indexes**

- HNSW on `person.embedding` and `claim.embedding` (`vector_cosine_ops`, `m=16`, `ef_construction=64`).
- Postgres FTS `tsvector` generated column on `claim.text` and `person.canonical_name`.
- Hybrid retrieval = reciprocal-rank fusion of FTS + vector + structured filters, implemented once in `echo/retrieval/hybrid.py`.

---

**Core contracts (echo/core/models.py)**

Every cross-boundary object is a Pydantic v2 model; the same models generate the OpenAPI schema, the TypeScript client (`openapi-typescript`), and the LLM tool schemas.

```python
class EvidenceRef(BaseModel):
    evidence_id: UUID
    tier: Literal["T0", "T1", "T2", "T3"]
    locator: Locator | None = None

class Claim(BaseModel):
    id: UUID
    claim_type: ClaimType
    text: str = Field(min_length=3, max_length=400)
    value: QuantValue | None = None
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

class AxisScore(BaseModel):
    axis: Axis
    score: float = Field(ge=0, le=100)
    confidence: float = Field(ge=0, le=1)
    trend: Trend
    drivers: list[Driver] = Field(max_length=3)
    risks: list[Driver] = Field(max_length=3)

class ScreeningResult(BaseModel):
    founder: AxisScore
    market: AxisScore
    idea_vs_market: AxisScore
    # deliberately no `overall` field, and no __add__ / mean helper
```

---

**Ingestion: the watcher contract (echo/watchers/*)**

- Files: `base.py`, `github.py`, `hackernews.py`, `arxiv.py`, `producthunt.py`, `cohorts.py`, `job_change.py`
- Import style: `from echo.watchers import GitHubWatcher`

- Base class `Watcher`
  - Class-level constants: `WATCHER_ID: str`, `ConfigModel: type[BaseModel]`, `PRECISION_PRIOR: float`, `COST_UNITS: int`
  - `async poll(cursor: Cursor) -> AsyncIterator[RawItem]` — pagination and rate limiting via injected `context.limiter`
  - `def to_signals(item: RawItem) -> list[Signal]` — pure, synchronous, unit-testable with fixtures
  - `def external_id(item: RawItem) -> str` — idempotency key, must be stable across re-crawls
  - Watchers **never** write to `person`, `claim`, or any score table. They emit `signal` rows and `signal.observed` events. Full stop.

- `GitHubWatcher`
  - `GitHubWatcherConfig`: `topics: list[str]`, `languages: list[str]`, `min_stars: int = 3`, `created_within_days: int = 90`, `exclude_orgs: list[str] = []`, `star_credibility_threshold: float = 0.4`
  - Signals: `repo.created`, `repo.velocity` (commits/day over first 90 days), `repo.first_contributor_added`, `repo.credible_star` (star from an account with its own shipping history), `release.published`
  - Anti-gaming: raw star count is **not** a signal. `credible_star` requires the starring account to pass an independent shipping check; star bursts with low account-age entropy are flagged `suspected_farming` and excluded from scoring.

- `HackerNewsWatcher`
  - `HNWatcherConfig`: `include_show_hn: bool = True`, `min_points: int = 5`, `author_history_depth: int = 50`
  - Signals: `launch.posted`, `launch.traction`, `author.comment_quality` (deterministic proxies only: length, question ratio, code-block presence — the *judgement* is later, by an agent, and stored as a claim not a score)

- `ArxivWatcher`
  - `ArxivWatcherConfig`: `categories: list[str]`, `first_author_only: bool = True`, `affiliation_transition_watch: bool = True`
  - Signals: `paper.published`, `affiliation.changed` (the strongest pre-spin-out tell available publicly)

- `CohortWatcher` — seeded/scraped rosters for accelerators, fellowships, **university innovation labs, and university entrepreneur/venture programs**. High precision, low recall. Produces `person_channel` edges directly.
  - `CohortWatcherConfig`: `cohort_kinds: list[str] = [accelerator, fellowship, university_lab, university_venture_program]`, `regions: list[str] = []` (region-scoped program/alumni lists, e.g. `DACH`, `US_east`), `program_allowlist: list[str] = []`.
  - The university name and its region are stored on the `channel` / `person_channel` edge as **sourcing metadata only** — used for candidate discovery, outreach citations, and memo context. The *program cohort itself* (a selective builder community) is a T2-observable channel and is scoreable; the school's name/rank/region is not a scoring feature. This is how "came out of MIT's innovation lab" surfaces a candidate and reads in the memo without re-encoding the credential gate.

- `JobChangeWatcher` — `left_employer` with no new employer within N days, from public profiles. Highest-precision pre-fundraise signal in the set; also the most privacy-sensitive, so it is gated behind `ECHO_ENABLE_JOB_SIGNALS` and never surfaces the raw source in the UI, only the derived claim.

- **Scheduler** (`echo/watchers/scheduler.py`): allocates crawl budget as `budget_i ∝ yield_i / cost_i`, where `yield_i` comes from `channel.yield_stats`. Cold channels get a fixed exploration floor (`ECHO_EXPLORE_FLOOR`, default 10% of total budget) so the model can't collapse onto whatever worked first.

---

**Identity resolution (echo/identity/*)**

- `resolve(signal) -> Resolution` where `Resolution ∈ {Matched(person_id, score), New(person), Ambiguous(candidates)}`
- Three phases:
  1. **Blocking** — cheap candidate generation on exact keys: normalized email, personal domain, handle string, `(surname, geo)`. Never scan the full table.
  2. **Scoring** — feature vector over the candidate pair:
     | Feature | Weight | Notes |
     |---|---|---|
     | handle exact match across platforms | 0.35 | |
     | name similarity (Jaro-Winkler, unicode-normalized) | 0.15 | |
     | shared co-occurrence (co-authors, co-contributors) | 0.20 | strongest non-trivial feature |
     | geo agreement | 0.05 | |
     | temporal plausibility | 0.05 | no teleportation between affiliations |
     | embedding cosine over bio/footprint | 0.20 | |
  3. **Thresholding** — `≥ 0.86` auto-merge; `0.62–0.86` → `identity_merge` review queue surfaced in the UI; `< 0.62` → new person.
- Every merge emits `person.merged` with the full feature vector in the payload. Reversal replays the log without the merge event.
- `ECHO_IDENTITY_AUTO_MERGE` can be set false for demos, forcing everything through the review queue (which is itself a good thing to show a judge).

---

**AI components (echo/agents/*)**

**The `LLMTask` contract**

Every model call in the system is an instance of one declared task. There are no ad-hoc `client.messages.create` calls outside `echo/llm/`.

```python
class LLMTask(BaseModel):
    task_id: str                      # stable, e.g. "deck.extract_claims"
    model: Literal["haiku", "sonnet"]
    prompt_version: str               # "v3" — bumped on any prompt edit; stored on every output
    InputModel: type[BaseModel]
    OutputModel: type[BaseModel]      # becomes the tool-use JSON schema
    max_tokens: int
    temperature: float = 0.0
    budget_ms: int                    # orchestrator kills and degrades past this
    retry: RetryPolicy = RetryPolicy(attempts=2, on=["schema_invalid", "timeout"])
    requires_evidence: bool = True    # if true, every output item must carry evidence_refs
```

- **Structured output is mandatory.** `OutputModel` is converted to an Anthropic tool schema; the model must call the tool. A response that fails Pydantic validation is retried once with the validation error appended, then fails the step with `AgentOutputError` — it is never coerced or regex-repaired.
- **Grounding gate.** When `requires_evidence=True`, the runner drops any output item whose `evidence_refs` is empty and increments `ungrounded_dropped`. Grounding rate is stored on the memo and displayed.
- **Model routing.** Haiku for extraction, classification, dedupe, and contradiction *candidate* generation (high volume, low judgement). Sonnet for axis reasoning, memo composition, adversarial critique, probe grading, and final contradiction adjudication.
- **Cost/latency accounting.** Every call writes a `trace_step` with tokens and cost. Per-opportunity budget defaults: `ECHO_LLM_BUDGET_USD=1.50`, `ECHO_LLM_BUDGET_MS=240000`. Exceeding the budget degrades gracefully (skip optional agents, widen intervals, flag the memo) rather than failing the decision.

**Agent catalogue**

| Id | Agent | Model | In → Out | Notes |
|---|---|---|---|---|
| A1 | `DeckExtractor` | haiku | deck pages → `list[Claim]` with `locator` | Page images + text. One claim per assertion; splits compound sentences. |
| A2 | `FootprintExtractor` | haiku | signals + public text → `list[Claim]` about a `Person` | Behavioural claims only; never scores. |
| A3 | `ClaimNormalizer` | haiku | raw claims → canonical claims | Unit normalization (`$40k MRR` → `{value:40000, unit:USD_MRR}`), dedupe via embedding + LLM adjudication of near-duplicates. |
| A4 | `ValidatorAgent` | sonnet | claim + retrieved evidence → `Verdict` | See below. |
| A5 | `FounderAxisReasoner` | sonnet | person dossier → `AxisScore` drivers/risks | **Returns drivers and risks, not the number.** The number comes from `FounderScorer`. |
| A6 | `MarketAxisReasoner` | sonnet | market dossier → rating + SWOT + assumptions | Must state TAM assumptions explicitly or the field is rejected. |
| A7 | `IdeaVsMarketReasoner` | sonnet | both dossiers → verdict + pivot thesis | Only agent permitted to output `pivot_viable`, and must name the pivot. |
| A8 | `ProbeGenerator` | sonnet | thin dossier → `ProbeSpec` | Cold-start core. See below. |
| A9 | `ProbeGrader` | sonnet | probe artefact + rubric → `list[Claim]` (T1) | Grades against a pre-registered rubric generated *before* the artefact is seen. |
| A10 | `MemoComposer` | sonnet | claims + axes + gaps → `MemoSections` | Every sentence carries `evidence_refs`. |
| A11 | `AdversaryAgent` | sonnet | full memo → `BearCase` | Must name 3 falsifying conditions + the evidence that would settle each. |
| A12 | `QueryPlanner` | haiku | NL string → `ConstraintSet` | For UC-5 multi-attribute reasoning. |
| A13 | `OutreachWriter` | sonnet | person + citing evidence → message | Rejects if `cited_evidence_id` is null. |

**A4 `ValidatorAgent` — detail** *(stretch goal 2)*

- Runs as an **independent second pass**, on a separate context from the extractor, with no access to the extractor's reasoning. Shared context defeats the purpose.
- Three checks, in order (cheapest first):
  1. **Internal consistency** — pairwise contradiction detection across all claims for an opportunity. Candidate pairs from embedding similarity + numeric-type match; adjudication by Sonnet. Catches "40 customers on slide 4 / 12 logos on slide 9." Cheap, high-yield, demos beautifully.
  2. **Memory consistency** — claim vs. prior claims by the same `Person` across earlier opportunities. Only possible because of persistent identity.
  3. **External corroboration** — targeted search/fetch per claim type, with a per-claim tool budget of 3 calls. Registry/incorporation lookups, comparable rounds, public traction proxies.
- Output: `Verdict{state, supporting: list[EvidenceRef], contradicting: list[EvidenceRef], rationale, confidence}`.
- **`cannot_verify` is a success, not a failure.** It is written as `unverifiable` with `trust_score = None`, surfaced in the memo's gap list, and it *raises* the memo's honesty metric.

**A8 `ProbeGenerator` — the cold-start mechanism**

When `evidence_mass(person) < ECHO_COLDSTART_THRESHOLD`, ECHO stops looking for evidence and starts generating it.

- `ProbeSpec`: `{kind, prompt, expected_artefact, time_box_minutes ∈ [30,60], rubric: list[RubricItem], anti_llm_controls: list[str]}`
- Four kinds: `scoping_memo`, `build_task`, `domain_questions` (three questions about the founder's own market that only an operator would answer specifically), `async_interview`.
- **The rubric is generated and frozen before the artefact is submitted**, hashed, and stored on the `probe` row. `ProbeGrader` receives the frozen rubric. This prevents post-hoc rationalization and makes grading auditable.
- `anti_llm_controls`: require artefacts tied to the founder's own private context (their own users, their own repo, a decision they actually made), plus a short async voice component. The goal is not LLM detection — it is asking questions whose answers require lived context.
- Probe results enter as **T1 evidence** and are scored by the same `FounderScorer` as any other artefact. No special-case path.

**Traceability (echo/llm/trace.py)** *(stretch goal 1)*

- Every agent invocation opens a `trace_step` with `parent_step_id`, producing a tree per `run_id`.
- Recorded: inputs (hashed if large), each tool call and result, intermediate conclusion, `evidence_refs`, latency, tokens, cost.
- `GET /api/runs/{run_id}/trace` returns the tree; the UI renders it inline under any conclusion. Since every conclusion already carries `evidence_refs`, "show me why" is a join, not a feature.

**Evaluation harness (evals/)**

- **Golden set:** 30 synthetic decks with *seeded* contradictions and *seeded* gaps, 20 real public founder footprints with hand-labelled claims, 10 cold-start profiles with deliberately thin data.
- Metrics, all gated in CI:
  | Metric | Target | Meaning |
  |---|---|---|
  | Claim extraction F1 | ≥ 0.85 | vs. hand labels |
  | Seeded-contradiction recall | ≥ 0.90 | the Validator's core job |
  | False-contradiction rate | ≤ 0.05 | crying wolf destroys trust faster than missing one |
  | Memo grounding rate | = 1.00 | every sentence has an evidence ref, by construction |
  | Fabrication rate on gaps | = 0.00 | a filled-in cap table is an automatic fail |
  | Score stability under paraphrase | σ ≤ 3 pts | rerun with reworded deck; large drift means the score is reading style |
  | Credential-blindness | pass | swap school / employer / **university / region** names in fixtures → score delta must be 0 |
  | Program-signal wired | pass | *removing* a **selective-program cohort** membership *does* move the score — proves the non-credential leg is live, not the school name |
- The last two are the ones that matter. Run them in CI on every prompt-version bump.

---

**Scoring engines (echo/scoring/*)**

Pure functions over evidence rows. No IO, no LLM calls, fully unit-tested. This is why the scores are defensible.

**Tier weights** (`echo/scoring/tiers.py`)

| Tier | Meaning | `tier_weight` | `trust_base` |
|---|---|---|---|
| T0 | Self-asserted, uncorroborated | 0.15 | 0.20 |
| T1 | Artefact-verifiable (deployed product, repo, probe output) | 0.75 | 0.55 |
| T2 | Third-party observable (HN points, cohort listing, citations) | 1.00 | 0.75 |
| T3 | Institutionally verified (registry, audited, direct reference) | 1.10 | 0.90 |

**`FounderScorer`**

```python
recency(e)   = 0.5 ** (age_days(e) / HALF_LIFE_DAYS)     # default 548 (18 months)
mass(e)      = base_weight[e.signal_type] * tier_weight[e.tier] * recency(e)
M_c          = Σ mass(e) for e in evidence_for_component(c)
component(c) = 100 * (1 - exp(-M_c / SATURATION))         # SATURATION default 3.0
```

- Components: `shipping`, `depth`, `pull`, `trajectory`. **Reported separately, always.** There is a weighted headline number for sorting only, and the UI must show the four components next to it.
- `trajectory` = normalized slope of `shipping + depth + pull` computed over 90/180/360-day windows from the event log. It is the only component that can be negative-signed in its trend.
- **Interval:**
  ```
  M_eff      = Σ_c M_c
  diversity  = number of distinct independence_groups
  half_width = clamp(5, 40, 40 * exp(-M_eff / 3) + 8 * exp(-diversity))
  confidence = 1 - half_width / 50
  ```
  Thin evidence → wide interval. The API returns `68 ± 22`; the UI is forbidden from rendering the point estimate without the interval (enforced by a shared `<ScoreWithInterval>` component that takes both or neither).
- `SATURATION` being small is what makes M1 (evidence tiers over evidence volume) real: one T1 artefact moves the score materially, 200 low-tier commits do not.
- **Feature allowlist** in `echo/scoring/allowlist.py`. Any `base_weight` key not on the list raises at import time.
  - **Allowlisted** (every leg artefact- or cohort-observable): `deployed_product`, `product_active_users`, `repo_release_cadence`, `credible_star`, `selective_program_membership` (innovation-lab / entrepreneur-program / accelerator cohort), `paper_first_author`, `team_formation`, …
  - **Not allowlisted** (credential proxies — memo-context only, raise `FEATURE_NOT_ALLOWLISTED` at import if referenced by a scorer): `university_name`, `university_rank`, `university_region`, `internship_employer_brand`, `investor_name`.
- **Compound signal** (the "strong builder" pattern, on non-credential legs). Selective-program membership **and** (a product with real users **or** a shipped artefact) needs no bespoke feature: each leg already carries its own `mass`, and being distinct `independence_group`s their co-occurrence both raises the affected components (Shipping/Pull) and narrows the interval via the `diversity` term. A thin explicit term makes the pattern legible in the memo without introducing a credential:
  ```python
  # only fires when ≥2 allowlisted legs from distinct independence_groups corroborate the same component
  compound_bonus(c) = 0.15 * clamp(0, 1, distinct_groups(c) - 1)   # multiplies component(c), capped
  ```
  Swapping a school name into any leg still moves the score by 0 — the bonus is derived purely from allowlisted, observable legs.

**`TrustScorer`** — per claim, never per company

```python
if not claim.falsifiable:
    return None, VerificationState.unverifiable          # null, not zero

base   = trust_base[max_tier(supporting)]
corrob = 0.10 * log2(1 + count_independent_groups(supporting))
contra = min(0.45 * len(contradicting), 0.60)
recency_factor = 0.5 ** (age_days / half_life[claim.claim_type])   # revenue decays fast, education never
trust  = clamp(0.0, 1.0, (base + corrob - contra) * recency_factor)
```

- `half_life[claim_type]`: `revenue` 90d, `traction` 120d, `partnership` 365d, `team_background` ∞, `market_size` 540d.
- `count_independent_groups` is the anti-echo-chamber term — three articles quoting one press release contribute one group.

**`ThreeAxisScorer`**

- Founder axis = f(FounderScore, team composition, founder-market-fit claims, red flags). The Founder Score is **one input**, not a substitute.
- Market axis = rating from `MarketAxisReasoner` mapped through explicit assumption checks; an unstated TAM assumption caps market confidence at 0.4.
- Idea-vs-Market = verdict from `IdeaVsMarketReasoner`; `pivot_viable` requires a named pivot or it is downgraded to `dead`.
- Returns `ScreeningResult`. There is no method that returns a single number from it.

**`DecisionPolicy`** — the thing that replaces averaging

```yaml
policy_version: v1
rules:
  - when: {founder: ">=70", market: bullish, idea: survives}
    action: fund
    label: "Conviction case"
  - when: {founder: ">=70", market: bullish, idea: pivot_viable}
    action: fund
    label: "Back the team, pivot thesis in memo"
  - when: {founder: ">=70", market: bear}
    action: pass_and_retain
    label: "Wrong market. Alert on this person's next venture."
    side_effect: watchlist.add(person_id)
  - when: {founder: "<70", market: bullish, idea: survives}
    action: probe
    label: "Is the team the constraint?"
  - default:
    action: pass
```

- Evaluated in order, first match wins. Stored as config, versioned, and the matched rule id is written onto the memo — so every decision can be explained as "rule 3 fired, here are the three axis values that triggered it."
- `pass_and_retain` is the rule that makes persistent memory pay off, and it is the one to demo.

---

**Orchestration (echo/pipeline/*)**

- `Stage` protocol: `async run(ctx: RunContext, opp: Opportunity) -> StageResult`. Stages declare `SLA_MS`, `BLOCKING: bool`, `DEGRADE: DegradePolicy`.
- Stage machine: `sourced → screened → scoring → diligence → [probing] → memo → decision`.
- **Idempotency:** every stage keyed by `(opportunity_id, stage, input_fingerprint)`. Re-running with identical inputs returns the cached `StageResult` and emits no new events. `input_fingerprint` is a stable hash over the claim/evidence ids consumed.
- **Degradation, not failure.** On SLA breach the stage does not throw; it emits `stage.breached`, applies its `DegradePolicy`, and continues:

| Stage | `SLA_MS` | Blocking | Degrade policy |
|---|---|---|---|
| `ingest_resolve` | 300 000 | no | route to human merge queue |
| `screen` | 120 000 | yes | none — hard gates are cheap and must complete |
| `score_axes` | 900 000 | yes | proceed with reduced confidence, mark `partial_scoring` |
| `diligence` | 21 600 000 | partial | proceed; unverified claims explicitly marked in memo |
| `probe` | 43 200 000 | yes (cold-start path only) | decide without probe, widen interval, flag |
| `memo` | 1 200 000 | yes | drop optional sections, never required ones |
| `decision` | 3 600 000 | yes | escalate to human with partial packet |

- Every transition writes `stage_timing` and emits `stage.entered` / `stage.exited`.
- Progress is streamed to the frontend over SSE (`GET /api/opportunities/{id}/stream`) with `stage`, `pct`, and the current `trace_step` summary — so the 24-hour machine is visibly working rather than a spinner.

---

**API surface (services/api)**

| Method | Path | Purpose |
|---|---|---|
| `POST` | `/api/applications` | Inbound apply. Body: `{company_name, deck: file}`. **Nothing else is required** — FAQ-4. Returns `{opportunity_id, eta}` |
| `GET` | `/api/opportunities` | Conviction queue. Query: `thesis_id`, `stage`, `sort`, `cursor`. Returns axis triples, never a merged score |
| `GET` | `/api/opportunities/{id}` | Full dossier: claims, axes, gaps, timings |
| `GET` | `/api/opportunities/{id}/stream` | SSE stage progress |
| `GET` | `/api/opportunities/{id}/memo` | Memo + adversarial + grounding rate |
| `POST` | `/api/opportunities/{id}/decision` | `{action, rationale}`. Writes outcome event → feeds channel yield |
| `GET` | `/api/persons/{id}` | Founder profile across ventures; score components + interval + evidence timeline |
| `GET` | `/api/persons/{id}/timeline` | Event-log projection |
| `POST` | `/api/query` | NL multi-attribute search. Returns matches + per-constraint match evidence + relaxations applied |
| `GET/PUT` | `/api/theses/{id}` | Thesis Console |
| `GET` | `/api/channels/yield` | Channel yield board + suggested unexplored channels |
| `GET` | `/api/runs/{run_id}/trace` | Reasoning trace tree |
| `POST` | `/api/probes/{id}/submit` | Founder-facing probe artefact upload |
| `GET` | `/api/identity/queue` | Ambiguous merges awaiting human decision |
| `GET` | `/api/metrics/cycle_time` | p50/p90 first-signal-to-decision, % within 24h |

- All responses are Pydantic models → OpenAPI → generated TS client. The frontend never hand-writes a type.
- Auth: single-tenant MVP, session cookie + role (`gp`, `analyst`, `founder`). Founder role sees only their own opportunity and probe.

---

**Frontend (apps/web)**

**Stack and conventions**

- Next.js 15 App Router, TypeScript `strict`, server components for read-heavy views, client components only where there is interaction or streaming.
- TanStack Query for client cache; server components fetch directly via the generated client.
- Tailwind + shadcn/ui primitives. Recharts for sparklines and distributions.
- `zustand` for ephemeral UI state only (panel open, filter draft). Nothing derived from the server lives in zustand.
- Design intent: **Notion-level approachability, Bloomberg-level density.** Dense tables, one accent colour, generous type scale on headings, no decorative chrome. Data ink over furniture.

**Design tokens** (`apps/web/styles/tokens.css`)

```
--surface / --surface-raised / --border
--text-primary / --text-secondary / --text-tertiary
--accent          (single brand accent, deep marine blue)
--tier-t0 … --tier-t3        (evidence tier chips — the only other colour scale in the app)
--verdict-bull / --verdict-neutral / --verdict-bear
--trend-up / --trend-flat / --trend-down
Type: Inter (UI), IBM Plex Mono (numbers — tabular figures, always)
```

**Route map**

```
/                         → redirect /queue
/queue                    Conviction Queue
/opportunity/[id]         Dossier (tabs: Axes · Claims · Memo · Trace · Timing)
/person/[id]              Founder Profile (spans ventures)
/thesis                   Thesis Console
/search                   NL multi-attribute search
/channels                 Sourcing graph + channel yield
/ops/cycle-time           Cycle-Time Board
/ops/identity             Identity merge review queue
/apply                    Public founder application (unauthenticated)
/probe/[token]            Founder-facing probe submission (unauthenticated, tokenized)
```

**Shared components — the ones that carry the product's principles**

| Component | Props | Invariant it enforces |
|---|---|---|
| `<AxisTriple>` | `{founder, market, ideaVsMarket, disagreement}` | Renders three columns side by side. **No prop accepts a single combined score.** When axes disagree it renders a `DISAGREEMENT` banner naming the conflict — because that disagreement is the thing the investor is paid to adjudicate |
| `<ScoreWithInterval>` | `{value, lo, hi, confidence}` | Throws in dev if `lo`/`hi` are missing. A point estimate cannot be rendered alone anywhere in the app |
| `<TrustChip>` | `{tier, corroborationCount, state}` | Inline chip after every memo sentence. `unverifiable` renders as a distinct grey "not verifiable" pill, never as a red zero |
| `<EvidencePopover>` | `{evidenceId}` | Click-through to the exact artefact: deck page with the bbox highlighted, or the archived snapshot with the excerpt highlighted |
| `<GapList>` | `{gaps}` | **Pinned at the top of the memo, not the bottom.** Gaps are a feature |
| `<TraceTree>` | `{runId}` | Lazy-loaded expandable reasoning tree under any conclusion |
| `<MomentumSparkline>` | `{series, window}` | Trend over time, never a single snapshot |
| `<ScoreComponents>` | `{shipping, depth, pull, trajectory}` | Four bars. Rendered adjacent to any headline founder number |

**Screen specs**

*`/queue` — Conviction Queue*
- Server component, cursor-paginated virtualized table (`@tanstack/react-virtual`), 200 rows without jank.
- Columns: Company · Founder(s) · `<AxisTriple>` compact · `<MomentumSparkline>` · Source channel · Time-in-stage (turns amber at 18h, red at 24h) · Action.
- Left rail: thesis selector, stage filter, "cold-start only" toggle, "axes disagree" toggle.
- The 60-second test: a GP picks tomorrow's calls without opening anything.

*`/person/[id]` — Founder Profile* — the screen no competitor has
- Header: name, `<ScoreWithInterval>`, `<ScoreComponents>`, "3rd venture · shipped twice · 71 → 78".
- Ventures rail: every `Opportunity` this person has ever appeared in, with the decision ECHO made and what happened.
- Evidence timeline: chronological, tier-coloured, filterable by component.
- "How we found them": the `person_channel` path, rendered as a chain.
- "What would move this": the cheapest single piece of evidence that would most narrow the interval, from `FounderScorer.next_best_evidence()`.

*`/opportunity/[id]` → Memo tab*
- Sections rendered from `memo.sections`; every sentence carries a `<TrustChip>`.
- Sticky `<GapList>` at top.
- Toggle: **Bull view / Bear view** — flips to the `AdversaryAgent` output in place. One control, disproportionately convincing.
- Footer: grounding rate, model + prompt version, matched decision rule, total cost, total latency.

*`/thesis` — Thesis Console*
- Form bound 1:1 to the `ThesisConfig` Pydantic model (generated types).
- On change → optimistic re-rank of a live preview of the queue beside the form. This is the proof that the Thesis Engine is configurable rather than hardcoded, and it takes two minutes to demo.

*`/ops/cycle-time` — Cycle-Time Board*
- p50/p90 first-signal-to-decision, stage-by-stage waterfall, SLA breach log, "% decided within 24h" as the single hero number.
- This is the most falsifiable claim in the product. Put the number on screen.

*`/apply` — founder application*
- Two fields: company name, deck upload. Nothing else. The restraint is the feature (FAQ-4) and it should be visibly deliberate — a line of copy stating that ECHO will find the rest.
- Post-submit: live SSE progress through the stages, with an honest ETA.

**Streaming and loading**

- React Suspense boundaries per panel; skeletons match final layout to avoid reflow.
- SSE hook `useStageStream(opportunityId)` updates the stage chip and progress bar.
- Optimistic decision writes with rollback on failure.
- Every empty state names the reason and the next action ("No cold-start candidates this week — widen the arXiv categories in Thesis").

---

**Error model (echo/core/errors.py)**

Every error payload contains `type`, `code`, `entity_id` when relevant, `message`, optional `details` (JSON), and a JSON path to the offending location.

- **`IngestError`** — watcher-side failures. Codes: `RATE_LIMITED`, `SOURCE_UNAVAILABLE`, `PARSE_FAILED`, `CURSOR_LOST`. Never fatal to a run; the scheduler retries with backoff and the channel's health is downgraded.
- **`IdentityError`** — `AMBIGUOUS_MATCH` (routes to review queue, not an exception path in practice), `MERGE_CYCLE`, `REVERT_TARGET_MISSING`.
- **`EvidenceError`** — `SNAPSHOT_HASH_MISMATCH` (archived artefact changed under us — the claim is demoted, not silently re-verified), `LOCATOR_OUT_OF_BOUNDS`, `SOURCE_UNREACHABLE`.
- **`AgentOutputError`** — `SCHEMA_INVALID` (after retry), `UNGROUNDED_OUTPUT` (missing `evidence_refs` when `requires_evidence`), `BUDGET_EXCEEDED`, `REFUSED`. Includes `prompt_version` and the raw tool-call payload in `details` for replay.
- **`ScoringError`** — `FEATURE_NOT_ALLOWLISTED` (raised at import time, not runtime — a credential feature can never reach production), `INSUFFICIENT_EVIDENCE` (informational; produces a wide interval rather than a failure), `AXIS_COLLAPSE_ATTEMPTED` (raised if any code path tries to average the triple; yes, this is a real guard with a real test).
- **`PolicyError`** — `NO_RULE_MATCHED` (impossible if a `default` exists; asserted at config load), `RULE_VERSION_MISSING`.
- **`SLABreach`** — not an exception. An **event** with `stage`, `budget_ms`, `actual_ms`, `degrade_action`. Recorded, surfaced, never swallowed.

---

**Environment and configuration** (via `python-decouple`)

```
ECHO_DATABASE_URL                     postgres+asyncpg dsn (required)
ECHO_REDIS_URL                        (required)
ECHO_OBJECT_STORE_URL / _BUCKET       (required)
ANTHROPIC_API_KEY                     (required)
ECHO_MODEL_FAST / ECHO_MODEL_DEEP     model ids for the haiku/sonnet routes
ECHO_LLM_BUDGET_USD                   default 1.50 per opportunity
ECHO_LLM_BUDGET_MS                    default 240000
ECHO_IDENTITY_AUTO_MERGE              default true
ECHO_IDENTITY_MERGE_THRESHOLD         default 0.86
ECHO_IDENTITY_REVIEW_THRESHOLD        default 0.62
ECHO_COLDSTART_THRESHOLD              evidence mass below which probes fire; default 1.2
ECHO_SCORE_HALF_LIFE_DAYS             default 548
ECHO_SCORE_SATURATION                 default 3.0
ECHO_EXPLORE_FLOOR                    crawl budget reserved for cold channels; default 0.10
ECHO_ENABLE_JOB_SIGNALS               default false (privacy-sensitive watcher)
ECHO_SLA_TOTAL_HOURS                  default 24
```

- Scoring constants live in config, not code, and are **stamped onto every `score_snapshot`**. A score computed last week under different constants is reproducible because the constants travel with it.

---

**Observability**

- Structured JSON logs; every log line carries `run_id`, `opportunity_id`, `stage`, `agent_id`.
- OpenTelemetry spans mirroring the `trace_step` tree, so the product-level trace and the infra-level trace share ids.
- Dashboards: funnel (signals → candidates → applications → memos → funded) per channel; p50/p90 stage latency; LLM cost per opportunity; grounding rate; contradiction detection rate; % of decisions inside 24h; identity review queue depth.
- **Score drift monitor:** nightly recompute of all Founder Scores under current constants; alert if any person's score moves >10 points without a corresponding new event. Silent drift means a bug in the projection.

---

**Security and privacy**

- Public artefacts only. Every evidence row stores its source URL and a content hash; provenance is displayed in the UI, never hidden.
- Deletion path: `POST /api/persons/{id}/redact` tombstones the person, purges blobs and excerpts, retains only the hash chain needed for log integrity. `redacted_at` propagates to all projections.
- The `JobChangeWatcher` is off by default and its raw source is never rendered — only the derived claim.
- Outreach is rate-limited per channel and requires `cited_evidence_id`; reply rate is tracked as a channel *quality* signal, so spammy channels self-demote.
- Bias audit job: score distributions sliced by geography, institution presence, and first-time-founder status, run weekly, published in `/ops`. The credential-blindness test is necessary but not sufficient — proxies leak, so measure the outcome.

---

**Implementation order**

1. Core contracts, enums, `emit()`, error classes — testable with no IO
2. Migrations: `event`, `person`, `person_alias`, `signal`, `evidence`, `claim`, `claim_evidence`, `opportunity`, `axis_score`
3. Event projections (`FounderScore`, `pipeline_stage`) + replay test proving projection == materialized column
4. `Watcher` base + GitHub + Hacker News watchers with fixture-driven `to_signals` tests (no network in tests)
5. Identity resolution: blocking, feature scoring, thresholds, merge/revert events, review queue
6. `LLMTask` runner: tool-schema generation, validation-retry, grounding gate, `trace_step` writes, budget accounting
7. `DeckExtractor` + `ClaimNormalizer` → claim/evidence graph populated end to end from one uploaded deck
8. `TrustScorer` + `ValidatorAgent` phase 1 (internal consistency) — first demoable "caught a contradiction" moment
9. `FounderScorer` with intervals, allowlist, and the credential-blindness test
10. `ProbeGenerator` + `ProbeGrader` + `/probe/[token]` submission page — the cold-start path
11. Three axis reasoners + `ThreeAxisScorer` + `DecisionPolicy` config loader
12. `MemoComposer` + `AdversaryAgent` + `GapList` + grounding-rate gate
13. Stage machine, SLA budgets, degradation policies, `stage_timing`, SSE streaming
14. API surface + generated TS client
15. Frontend: `/queue` → `/opportunity/[id]` → `/person/[id]` → `/thesis` → `/ops/cycle-time`
16. `ValidatorAgent` phases 2–3, `QueryPlanner` + `/search`, channel yield model + `/channels`
17. Eval harness in CI; bias audit job

If time runs out, cut in reverse order from 17. The data and reasoning layers are 55% of the score; protect 1–13 first.

---

**Acceptance checklist**

*Data layer*
- `event` is append-only; a DB role test proves no code path outside `emit()` can insert
- Replaying the event log from scratch reproduces every projection byte-identically
- `signal` writes are idempotent under re-crawl: running a watcher twice over the same window produces zero new rows
- Identity resolution merges two aliases of the same person and the merge is reversible without data loss
- Ambiguous matches land in the review queue rather than being auto-merged or dropped
- A `Person` retains their Founder Score across two different `Opportunity` rows, and the second application visibly starts from the prior score
- `claim` rows carry a `locator` that resolves to the exact deck page and bbox
- `evidence` snapshot hashes are verified on read; a changed source demotes the claim rather than silently re-verifying
- Three blogs quoting one press release count as **one** independence group

*Scoring*
- `FounderScorer` is a pure function: same evidence rows → identical output, no IO
- Every score returned by the API carries an interval; a point estimate alone is impossible to construct through the public type
- Thin evidence produces a visibly wider interval than rich evidence on the same nominal score
- Swapping school, employer, university, or region names in fixtures produces a score delta of exactly 0
- Removing a selective-program (innovation-lab / entrepreneur-program) cohort membership *does* change the score — proving the non-credential leg is wired, and that the compound bonus rides on observable legs rather than the institution's name
- Adding a non-allowlisted feature raises at import time, not at runtime
- One T1 artefact outweighs 200 T0 signals
- `trust_score` is `None` — never 0 — for unverifiable claims, and the API round-trips the null
- No code path can average the three axes; `AXIS_COLLAPSE_ATTEMPTED` has a test that proves it
- Decision policy writes the matched rule id onto the memo; every decision is explainable as "rule N fired on these three values"
- `pass_and_retain` adds the person to the watchlist and re-alerts on their next venture

*AI*
- Every LLM call goes through `LLMTask`; a lint rule fails the build on a raw client call outside `echo/llm/`
- A malformed model output is retried once with the validation error, then fails cleanly — never coerced, never regex-repaired
- Outputs missing `evidence_refs` under `requires_evidence` are dropped and counted, not passed through
- Memo grounding rate is 1.00 on the golden set; every sentence resolves to at least one evidence row
- Seeded contradictions are caught at ≥ 0.90 recall with ≤ 0.05 false-contradiction rate
- The Validator runs on a context independent of the extractor
- Missing financials produce "Cap table: not disclosed" and never a fabricated number — fabrication rate on the golden set is exactly 0
- Probe rubrics are frozen and hashed before the artefact is submitted; the grader cannot see an ungraded rubric
- Rerunning the pipeline on a paraphrased deck moves scores by σ ≤ 3 points
- `trace_step` produces a complete tree for every run; every conclusion in the UI expands to its reasoning and its evidence
- Exceeding the LLM budget degrades (skips optional agents, widens intervals, flags the memo) rather than failing the decision

*Pipeline*
- Re-running a stage with identical inputs returns the cached result and emits no new events
- An SLA breach emits an event and applies its degrade policy; it never throws and never silently stalls
- Every stage transition writes `stage_timing`
- The Cycle-Time Board reports p50/p90 first-signal-to-decision and % within 24h from real data

*Frontend*
- `<AxisTriple>` has no prop that accepts a combined score
- `<ScoreWithInterval>` throws in dev when given a value without bounds
- Memo gaps render pinned at the top, never appended at the bottom
- Every trust chip click-through highlights the exact source region
- Bull/Bear toggle swaps the memo in place with no refetch flash
- Editing the thesis re-ranks the live queue preview without a page reload
- The apply form has exactly two inputs
- The queue renders 200 rows virtualized without frame drops
- Every empty state names its cause and its next action

---

**Non-functional requirements**

- **Determinism:** given a frozen event log and frozen config constants, all scores, rankings, and decision-rule matches are byte-reproducible. LLM calls are cached by `(task_id, prompt_version, input_hash)` so a replayed run is deterministic end to end.
- **Reproducibility of judgement:** every stored score carries `computed_from_event_id`, `policy_version`, `prompt_version`, and the scoring constants in force. A decision made three months ago can be reconstructed exactly, including what ECHO did *not* know at the time.
- **Latency:** p95 queue load < 400 ms; p95 memo render < 800 ms; p50 first-signal-to-decision under 6 h, p90 under 24 h.
- **Cost:** ≤ $1.50 of inference per opportunity end to end; hard budget with graceful degradation, tracked per run in `trace_step`.
- **Scale target (MVP):** 100k persons, 1M signals, 5M evidence rows, 50 concurrent pipeline runs on a single Postgres instance.
- **Extensibility:** watchers, agents, scorers, and decision rules are all registry-based plugins. Adding a source means writing one `Watcher` subclass and one fixture test — no changes to scoring, pipeline, or UI.
- **Auditability:** any number on any screen answers "why" in at most two clicks — to the evidence, then to the artefact.
