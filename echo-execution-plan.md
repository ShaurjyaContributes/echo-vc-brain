# ECHO — End-to-End Execution Plan (for a team of coding agents)

**This is the *how we build it* document.** The *what* lives in
`echo-vc-brain-product-spec.md` (product) and `echo-implementation.md` (technical
reference — schema, contracts, tech stack, acceptance checklist). This plan does
**not** restate those; it references them by section and adds the execution layer:
workstream boundaries, the dependency DAG, parallelization waves, and the
create → deploy → check gates.

Read order for an agent picking up work: (1) this file's *Coordination model* and
*Ponytail guardrails*, (2) your workstream block, (3) the referenced sections of
`echo-implementation.md`.

---

## 0. Coordination model — how the pods stay out of each other's way

The whole plan hinges on one idea: **freeze the type contracts first, then the
Pydantic models are the API between pods.** Once `echo/core/models.py`, the enums,
the DB schema, and `emit()` exist, eight pods build in parallel against typed
seams and fixtures — nobody waits on anybody's runtime.

**One pod owns each directory. No file has two owners.**

| Pod | Owns (write access) | Consumes (read-only) |
|---|---|---|
| **P0 Foundation** | `echo/core/*`, `migrations/*`, `echo/config.py`, `docker-compose.yml`, CI skeleton, `retrieval/` interface stub | — |
| **P-A Memory/Ingest** | `echo/watchers/*`, `echo/identity/*`, `echo/sourcing/*` | core models |
| **P-B Graph/LLM/Trust** | `echo/llm/*`, `echo/graph/*`, `echo/retrieval/hybrid.py`, `echo/agents/{deck_extractor,footprint_extractor,claim_normalizer,validator}.py` | core models |
| **P-C Scoring** | `echo/scoring/*` | core models |
| **P-D Reasoning agents** | `echo/agents/{founder_axis,market_axis,idea_vs_market,probe_generator,probe_grader,memo_composer,adversary,query_planner,outreach_writer}.py` | `echo/llm`, scoring outputs |
| **P-E Orchestration** | `echo/pipeline/*` | all stage impls (via `Stage` protocol) |
| **P-F API** | `services/api/*`, TS-client generation | core models, pipeline, scoring |
| **P-G Frontend** | `apps/web/*` | generated TS client only |
| **P-H Eval/Ops** | `evals/*`, `echo/ops/*` (bias audit, drift monitor), observability, CI gates | everything, read-only |

`echo/agents/` is shared between P-B and P-D but they own **disjoint files** — no
conflict. `echo/retrieval/hybrid.py` is written by P-B but its *interface* is frozen
in Phase 0 because P-D's QueryPlanner also consumes it.

**Contract-change protocol:** any edit to `echo/core/models.py` or a migration after
Phase 0 freeze is a broadcast event — the owning pod opens a PR labeled
`contract-change`, and P-F regenerates the TS client. Nobody edits generated types.

---

## 1. Ponytail guardrails — the anti-overlap rules (enforced in review)

These are the seams where duplication would otherwise creep in. A PR that violates
one gets bounced.

1. **One write path for events.** Only `echo.core.events.emit()` inserts into
   `event`. Enforced by lint rule + a DB role with no `INSERT` on `event`
   (impl §Database). Nobody writes a second event helper.
2. **One source of truth for types.** Pydantic models → OpenAPI → TS client → LLM
   tool schemas, all generated. Frontend and agents never hand-write a type.
3. **One retrieval implementation.** `echo/retrieval/hybrid.py` (RRF of FTS +
   vector + filters) serves *both* Validator candidate-gen and QueryPlanner search.
   Do not build a second retriever.
4. **One interval-rendering component.** `<ScoreWithInterval>` is the only way a
   founder number reaches the screen. No raw point estimates anywhere (impl §Frontend).
5. **One axis-triple type.** `ScreeningResult` has no `overall` field and no mean
   helper; `<AxisTriple>` accepts no combined score. `AXIS_COLLAPSE_ATTEMPTED` guards it.
6. **One LLM entrypoint.** Every model call is an `LLMTask`; no `client.messages.create`
   outside `echo/llm/`. Lint rule fails the build otherwise.
7. **Projections, not parallel state.** `founder_score`, `pipeline_stage` etc. are
   computed from the event log, never mutated in place. No pod maintains a shadow copy.
8. **Config, not branches.** Thesis, decision policy, scoring constants, SLA budgets
   are config objects, versioned and stamped onto outputs — not hardcoded `if`s.
9. **Reuse `CohortWatcher`** for university innovation labs / entrepreneur programs
   (already folded into its config in `echo-implementation.md`). No separate
   `university.py`. University name/rank/region is sourcing metadata + memo context,
   never a scoring feature — the allowlist enforces this.
10. **Do not build the out-of-scope list:** portfolio monitoring, follow-on, fund
    ops, exit, LP reporting, cap-table modelling, e-sign, wire, multi-tenant billing
    (impl §Scope). No UI, no tables, no endpoints for these.

---

## 2. Deployment topology & environments (kept deliberately small)

Ponytail: no Kubernetes for an MVP that targets one Postgres instance.

- **Local dev:** `docker-compose up` → postgres 16 (+pgvector +ltree), redis, minio,
  api, worker, web. Alembic migrations run on boot. Seed script loads golden fixtures.
- **CI (GitHub Actions):** lint (`ruff`), type (`mypy --strict` + `tsc --noEmit`),
  `pytest` against a Postgres service container, frontend build, and the **eval gate**
  (runs on any `prompt_version` bump). Green CI is the merge gate.
- **Staging/prod:** three containers (api, worker, web) on a single host via the same
  compose file, or a PaaS (Fly.io / Render). Managed Postgres with pgvector +
  managed Redis + an S3-compatible bucket (R2/S3/MinIO). Secrets via env
  (impl §Environment). One migration step in the deploy pipeline. Add read replicas
  or a second worker only when the funnel dashboard shows a real bottleneck — not before.
- **Observability:** structured JSON logs (`run_id`/`opportunity_id`/`stage`/`agent_id`),
  OTel spans mirroring the `trace_step` tree, dashboards per impl §Observability.

---

## 3. Phase 0 — Foundation (critical path, blocks everything)

**One small pod, ~first slice of the build. Everything downstream is blocked until
the contracts freeze, so this is the one place to move fast and carefully, not lazily.**

Deliverables:
1. **Repo scaffold** — `echo/` package, `apps/web/`, `services/api`, `services/worker`,
   `migrations/`, `evals/`. Tooling: `uv`/`poetry`, `ruff`, `mypy --strict`, `pytest`,
   `pre-commit`, GitHub Actions skeleton. Next.js 15 strict TS app shell.
2. **`echo/core/enums.py`** — every Postgres enum mirrored 1:1 as a `StrEnum`.
3. **`echo/core/models.py`** — all cross-boundary Pydantic v2 models: `EvidenceRef`,
   `Claim` (+ the `trust_null_iff_unverifiable` validator), `AxisScore`,
   `ScreeningResult` (no `overall`), `QuantValue`, `Locator`, `ThesisConfig`,
   `ProbeSpec`, `Verdict`, `MemoSections`, `ConstraintSet`, `Signal`, `Resolution`,
   `LLMTask`, `StageResult`, `RunContext`. These are the frozen seams.
4. **`echo/core/errors.py`** — the full error taxonomy (impl §Error model).
5. **`echo/core/events.py`** — `emit()` + the Pydantic payload registry validated per
   `event_type` on write. The *only* event write path.
6. **`migrations/`** — every table in impl §Database, native PG enums, `uuid7` ids,
   `created_at`, projection columns with `computed_at`/`computed_from_event_id`,
   soft-delete `redacted_at`, partitioning + BRIN/GIN/HNSW/FTS indexes. The DB role
   that exposes only `emit()` for `event` inserts.
7. **Event projection framework** — `project(entity, at_event_id) -> materialized`,
   plus the **replay test harness** proving projection == materialized column
   byte-identically.
8. **`echo/config.py`** — `python-decouple`, all `ECHO_*` vars, scoring constants that
   stamp onto every score snapshot.
9. **`echo/retrieval/interface.py`** — frozen `hybrid_search(...)` signature (impl is
   P-B's, but the type is needed now).
10. **`docker-compose.yml`** + seed script + a `make dev` / `make test` entrypoint.

**Exit gate (Phase 0 freeze):** replay test green; `emit()` is the only insert path
(role test proves it); TS client generates from the OpenAPI stub; `docker-compose up`
brings the stack healthy. **On green, broadcast "contracts frozen" — Wave 1 starts.**

---

## 4. Workstreams (Wave 1 — all parallel after Phase 0 freeze)

Each block: scope → key files → depends-on → definition-of-done (maps to
`echo-implementation.md` §Acceptance checklist, which is the check side of
create/deploy/check).

### P-A — Memory & Ingestion  *(Data Architecture, 30% — highest scoring lever)*
- **Scope:** `Watcher` base + GitHub, Hacker News, arXiv (live) + Cohorts (incl.
  university labs/entrepreneur programs), JobChange (gated). Scheduler (yield/cost
  budget + explore floor). Identity resolution (blocking → feature scoring →
  thresholds → merge/revert events → review queue). Sourcing graph (`person_channel`).
  Channel yield model (C6).
- **Depends on:** core models, `emit()`. **No network in tests** — fixture-driven
  `to_signals`.
- **DoD:** signal writes idempotent under re-crawl (0 new rows); two aliases merge
  reversibly with no data loss; ambiguous → review queue not auto-merge; a Person
  keeps their Founder Score across two Opportunities; star-farming excluded;
  `credible_star` requires independent shipping check; university/region stored as
  channel metadata only. *(impl checklist: Data layer.)*

### P-B — Claim/Evidence Graph, LLM Runner, Trust  *(Intelligence core + stretch goals 1–2)*
- **Scope:** `echo/llm/` — `LLMTask` runner (tool-schema gen, mandatory structured
  output, validation-retry-once-then-fail, grounding gate, `trace_step` writes, cost/
  latency/budget accounting, `(task_id, prompt_version, input_hash)` cache).
  `trace.py` (the reasoning tree, stretch goal 1). Agents: `DeckExtractor`,
  `FootprintExtractor`, `ClaimNormalizer`, `ValidatorAgent` (phase 1: internal
  consistency). `echo/graph/` claim+evidence write helpers (dedupe, independence
  groups, snapshot hashing). `echo/retrieval/hybrid.py`.
- **Depends on:** core models, `emit()`, retrieval interface.
- **DoD:** deck → atomic claims with resolving `locator`; malformed output retried
  once then fails cleanly (never coerced/regex-repaired); ungrounded outputs dropped
  & counted; Validator runs on a context independent of the extractor; three blogs
  quoting one press release = one independence group; snapshot-hash mismatch demotes
  the claim. *(impl checklist: AI, parts of Data layer.)*

### P-C — Scoring engines  *(pure functions — TDD-heavy, most parallelizable)*
- **Scope:** `tiers.py`, `FounderScorer` (mass/recency/saturation, interval,
  allowlist, compound-corroboration term on non-credential legs, `next_best_evidence`),
  `TrustScorer` (per-claim, half-lives, independence term), `ThreeAxisScorer`,
  `DecisionPolicy` (config loader, first-match, writes matched rule id).
- **Depends on:** core models only. **No IO, no LLM** — this is why scores are defensible.
- **DoD:** pure (same rows → identical output); every score carries an interval and a
  point estimate is unconstructable through the public type; thin evidence → visibly
  wider interval; **swapping school/employer/university/region → delta exactly 0**;
  **removing a program-cohort membership *does* move the score**; one T1 outweighs
  200 T0; non-allowlisted feature raises at import; no path averages the axes
  (`AXIS_COLLAPSE_ATTEMPTED` test); `pass_and_retain` adds to watchlist. *(impl
  checklist: Scoring.)*

### P-D — Reasoning agents  *(Sonnet — judgement, not numbers)*
- **Scope:** `FounderAxisReasoner`, `MarketAxisReasoner` (rejects unstated TAM),
  `IdeaVsMarketReasoner` (only agent that may output `pivot_viable`, must name pivot),
  `ProbeGenerator` (frozen+hashed rubric before artefact), `ProbeGrader`,
  `MemoComposer` (every sentence carries `evidence_refs`, `padding_guard`),
  `AdversaryAgent` (3 falsifying conditions), `QueryPlanner` (NL → ConstraintSet),
  `OutreachWriter` (rejects null `cited_evidence_id`).
- **Depends on:** `echo/llm` (P-B), scoring output shapes (P-C). Build against LLM
  runner + fixtures; wire real scores at integration.
- **DoD:** reasoners return drivers/risks/verdicts **not the number**; probe rubric
  frozen & hashed pre-submission; missing financials → "not disclosed", fabrication
  rate 0; memo grounding rate 1.00. *(impl checklist: AI.)*

### P-E — Orchestration
- **Scope:** `Stage` protocol, stage machine
  (`sourced→screened→scoring→diligence→[probing]→memo→decision`), per-stage SLA
  budgets + degrade policies (degrade, never throw), idempotency by
  `(opportunity_id, stage, input_fingerprint)`, `stage_timing`, SSE progress fan-out.
  **Thesis hard-gate `screen` stage** lives here.
- **Depends on:** the `Stage` protocol (frozen in Phase 0). Builds against **stub
  stages** first; swaps in real stages at integration.
- **DoD:** re-run with identical inputs returns cached result, emits no new events;
  SLA breach emits event + applies degrade, never throws; every transition writes
  `stage_timing`. *(impl checklist: Pipeline.)*

### P-F — API surface
- **Scope:** every endpoint in impl §API surface (applications, opportunities, memo,
  decision, persons+timeline, query, theses, channels/yield, runs/trace, probes,
  identity/queue, metrics/cycle_time, **persons/{id}/redact**). Auth: session cookie +
  role (`gp`/`analyst`/`founder`, founder scoped to own opportunity/probe). SSE.
  OpenAPI → `openapi-typescript` client generation in CI.
- **Depends on:** core models; stubs service calls until pipeline/scoring land.
- **DoD:** apply body is `{company_name, deck}` and nothing else; all responses are
  Pydantic → generated TS; `trust_score: null` round-trips; redaction tombstones +
  purges blobs, retains hash chain. *(impl checklist: parts of AI/Data + API.)*

### P-G — Frontend
- **Scope:** shared components (`<AxisTriple>`, `<ScoreWithInterval>`, `<TrustChip>`,
  `<EvidencePopover>`, `<GapList>`, `<TraceTree>`, `<MomentumSparkline>`,
  `<ScoreComponents>`) then screens: `/queue`, `/opportunity/[id]` (Axes·Claims·Memo·
  Trace·Timing), `/person/[id]`, `/thesis`, `/search`, `/channels`, `/ops/cycle-time`,
  `/ops/identity`, `/apply`, `/probe/[token]`. Tokens, SSE hook, virtualized queue.
- **Depends on:** **generated TS client only.** Builds against MSW mocks from day one;
  no blocking on live API.
- **DoD:** `<AxisTriple>` has no combined-score prop; `<ScoreWithInterval>` throws in
  dev without bounds; gaps pinned top; trust-chip click highlights exact region;
  Bull/Bear toggle swaps in place; thesis edit re-ranks live preview; apply form has
  exactly two inputs; 200 rows virtualized without drops; every empty state names
  cause + next action. *(impl checklist: Frontend.)*

### P-H — Eval harness, Ops, CI gates  *(the "check" backbone)*
- **Scope:** golden set (30 synthetic decks w/ seeded contradictions+gaps, 20 real
  footprints hand-labelled, 10 thin cold-start profiles). CI-gated metrics (extraction
  F1, contradiction recall/false-rate, grounding=1.00, fabrication=0, paraphrase σ≤3,
  credential-blindness). Bias audit job, score-drift monitor, funnel/latency/cost
  dashboards, OTel wiring.
- **Depends on:** reads everything; lands metrics incrementally as WSs deliver.
- **DoD:** every metric in impl §Evaluation harness gated in CI on prompt-version bump;
  drift monitor alerts on >10pt moves with no new event. *(impl checklist: all
  "= target" rows.)*

---

## 5. Dependency DAG & waves

```
Phase 0 (Foundation) ── freeze contracts ──┐
                                            ▼
   ┌─────────────┬─────────────┬────────────┬────────────┬────────────┐
 Wave 1 (parallel):
   P-A Memory    P-B Graph/LLM  P-C Scoring   P-E Orch(stub) P-F API(stub) P-G FE(mock) P-H Eval(scaffold)
   │             │              │
   │             └── LLM runner ready ──► P-D Reasoning agents (Wave 1b)
   │
 Wave 2 (integration — vertical slices, see §6):
   P-E swaps stub stages → real (needs P-B claims, P-C scores, P-D reasoners)
   P-F swaps stub services → real (needs P-C, P-E)
   P-G swaps MSW → generated client (needs P-F live)
 Wave 3 (stretch/secondary):
   Validator phases 2–3 (P-B) · QueryPlanner+/search (P-D+P-G) · channel yield+/channels (P-A+P-G)
 Wave 4 (deploy + check): §7
```

Critical path: **Phase 0 → P-B LLM runner → P-D → P-E integration → P-F → P-G**.
P-A and P-C run fully in parallel off Phase 0 and only rejoin at Wave 2. Protect the
critical path; if a pod stalls, pull from P-H (evals) which is never on the path.

---

## 6. Integration milestones (thin vertical slices — demo something early)

Build the spine end-to-end before widening. Each milestone is a demoable state.

- **M1 — Walking skeleton:** `/apply` deck upload → `DeckExtractor` → claims in graph
  → `TrustScorer` → single stubbed axis → stub memo → visible in `/opportunity/[id]`.
  Proves the emit→project→render spine. *(P0+P-B+P-F+P-G minimal.)*
- **M2 — Real decision:** full `ThreeAxisScorer` + `DecisionPolicy` + `MemoComposer` +
  `AdversaryAgent` + `GapList` + `ValidatorAgent` phase 1. **The "caught a
  contradiction + cannot-verify" demo.** *(+P-C+P-D.)*
- **M3 — Persistence (P5, the differentiator):** live watchers + identity resolution
  merging two aliases → `/person/[id]` showing Founder Score carried across ventures
  ("3rd venture · shipped twice · 71→78"). *(+P-A.)*
- **M4 — Cold start:** thin footprint fires `ProbeGenerator` → `/probe/[token]`
  submission → `ProbeGrader` → T1 evidence → decision with wide-then-narrowed interval.
- **M5 — SLA + stretch:** `/ops/cycle-time` with real p50/p90; then Validator phases
  2–3, `/search`, `/channels`, `<TraceTree>`.

---

## 7. Deploy & check runbook

**Deploy:** migrations run in CI-gated pipeline → api/worker/web containers to
staging → smoke test (apply a golden deck, assert a memo renders with grounding
1.00) → promote to prod. Rollback = redeploy previous image; the event log is
append-only so no data migration rollback is ever needed.

**Check (the acceptance sweep):** P-H runs the full `echo-implementation.md`
§Acceptance checklist as an automated suite, grouped Data / Scoring / AI / Pipeline /
Frontend. The build is not "done" until every box is green in CI. Manual demo pass:
the three-click path (Queue → Founder Profile → Memo), the thesis live re-rank, and
the cycle-time hero number.

**Non-functional gates (impl §Non-functional):** determinism (frozen log + config →
byte-reproducible scores), ≤$1.50 inference/opportunity with graceful degradation,
p95 queue <400ms / memo <800ms, "why" answerable in ≤2 clicks.

---

## 8. If time runs out — cut order

Reverse of build order (impl §Implementation order): drop from Wave 3 first
(channel yield, `/search`, Validator phases 2–3, `/channels`), then trim P-G to the
three-click demo path. **Never cut Phase 0 → M3** — the data + reasoning layers are
55% of the score and the persistence demo (P5) is the differentiator no competitor has.

---

*Coverage self-check: every component C1–C16, all five entity types, the watcher/
LLMTask/scoring/orchestration contracts, the error model, env config, observability,
security/privacy (redaction, job-signal gating, bias audit), and the full acceptance
checklist are each owned by exactly one pod above. Out-of-scope items are explicitly
not built.*
