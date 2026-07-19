# ECHO — The VC Brain

**A sourcing-first operating system for a fund that writes $100K checks in 24 hours.**

*Product description, use case map, and component breakdown for Challenge 02 (Maschmeyer Group × Hack-Nation).*

---

## 1. What the brief is actually asking for

The brief reads as "build a VC copilot." It isn't. Underneath the framing there are five distinct hard problems, and a submission is judged on how many of them it takes seriously rather than on how much of the pipeline it renders.

| # | The real problem | Why it's hard | Consequence if ignored |
|---|---|---|---|
| P1 | **Pre-fundraise discovery** | The best founders emit weak, scattered, non-standard signals (a commit, a demo, a paper, a cohort listing) months before they emit a pitch deck. Nobody indexes intent-to-build. | You've built a filtered Crunchbase. Least commercial competition here → most differentiation lost. |
| P2 | **Cold start / pre-track-record** | A first-time founder with no repo, no funding, no network has near-zero machine-readable history. Any model trained on track record re-encodes the network gate. | The brief says this explicitly caps your Data Architecture score (30%). This is the single biggest scoring lever. |
| P3 | **Claim verification under time pressure** | Decks assert; nothing verifies. Diligence normally takes weeks because verification is manual. 24 hours forbids that. | Fast decisions become confident hallucinations. Trust Score becomes decoration. |
| P4 | **Non-collapsible judgement** | Founder quality, market quality, and idea-market fit genuinely disagree. Averaging destroys the information an investor needs. | A single 0–100 score that hides "great team, dead idea" — the most common real VC situation. |
| P5 | **Identity persistence** | The unit that compounds is the *person*, not the company. A founder who ships and fails should start their next attempt ahead, not from zero. | A CRM. Memory that resets is not memory. |

Everything below is organised around those five problems.

### The product thesis in one paragraph

> Capital is allocated on *legibility*, not merit. A founder gets funded when a partner can see them clearly and quickly. ECHO is a machine that manufactures legibility: it continuously watches where builders leave traces, converts those traces into evidence-graded claims about a person, maintains a persistent Founder Score that follows the human across ventures, and — when a founder has no traces at all — actively generates evidence instead of waiting for it. The output is not a ranking. It is a decision an investor can sign in 24 hours, with every line traceable to the artefact that produced it.

**Name.** ECHO — echolocation: seeing what is invisible by emitting a signal and listening to what comes back. That is literally the outbound loop, and it fits the Maschmeyer dolphin.

---

## 2. Positioning

| | Harmonic / Specter / Crunchbase | Affinity / Attio | **ECHO** |
|---|---|---|---|
| Core object | Company | Relationship | **Person (founder), across ventures** |
| Trigger | Company exists / raised | Someone in your network met them | **A human started building** |
| Output | A list | A pipeline view | **A signed-off memo + check decision** |
| Verification | None (aggregated) | None | **Per-claim evidence tier + contradiction flags** |
| Cold-start founder | Invisible | Invisible unless introduced | **First-class citizen (Section 6)** |
| Time to decision | N/A | Weeks | **Instrumented, target < 24h** |

**One-line pitch:** *Credit scoring for founders — so capital can be underwritten in a day instead of intermediated for a month.*

---

## 3. Use case map

### 3.1 Actors

| Actor | Goal | What ECHO owes them |
|---|---|---|
| **Investor / GP** (primary) | Deploy $100K into the right people faster than rivals, without lowering the bar | Ranked conviction queue, decision-ready memos, honest uncertainty |
| **Founder — inbound** | Get a real answer fast, without connections | Deck + name is the whole application; answer in 24h; reasons given |
| **Founder — outbound (doesn't know they're a candidate)** | Be found | Credible, specific outreach that respects their time |
| **Analyst / Chief of Staff** | Keep the funnel honest | Diligence queue, gap log, override tools |
| **Platform / ops** | Prove the machine is working | Channel yield, funnel conversion, cycle-time telemetry |

### 3.2 Journey map

```
                     ┌───────────────── OUTBOUND ─────────────────┐
                     │  Watchers → Candidate → Fit gate → Outreach │
                     │  (GitHub, HN, PH, arXiv,     │      ↓       │
                     │   patents, hackathons,       │  Application │
                     │   accelerator cohorts)       │   triggered  │
                     └──────────────────────────────┴──────┬───────┘
                                                           │
  INBOUND: deck + company name ──────────────────────────► ▼
                                             ┌─────────────────────────┐
                                             │ SCREEN (first-pass kill)│  ~2 min
                                             └────────────┬────────────┘
                                                          ▼
                                             ┌─────────────────────────┐
                                             │ 3-AXIS SCORING          │  ~15 min
                                             │ Founder │ Market │ I-v-M│
                                             └────────────┬────────────┘
                                                          ▼
                                             ┌─────────────────────────┐
                                             │ DILIGENCE: truth-gap    │  ~2–6 h
                                             │ verify · probe · flag   │
                                             └────────────┬────────────┘
                                                          ▼
                                             ┌─────────────────────────┐
                                             │ MEMO + per-claim Trust  │
                                             │ + adversarial view      │
                                             └────────────┬────────────┘
                                                          ▼
                                        DECISION: fund / pass / probe-more
                                                          │
                                     outcome ─────────────┴──────► MEMORY
                                     (updates Founder Score + channel yield)
```

### 3.3 Use cases

| ID | Use case | Actor | Entry | ECHO does | Output |
|---|---|---|---|---|---|
| **UC-1** | *Find them before they raise* | Investor | Standing thesis | Watchers score every new signal against thesis; conviction accumulates | Ranked candidate queue w/ momentum trend |
| **UC-2** | *Activate a cold candidate* | Investor | UC-1 hit crosses threshold | Drafts outreach citing the specific artefact that impressed | Sent message → application started |
| **UC-3** | *Apply with nothing but a deck* | Founder | Public apply link | Extracts claims, resolves identity, back-fills public footprint | Decision in ≤24h + reasons |
| **UC-4** | *Kill the obvious no* | System | Post-application | Hard-gate on thesis (stage/geo/sector/legal) + non-viability heuristics | Pass w/ reason, ≤2 min, logged not deleted |
| **UC-5** | *Ask a compound question* | Investor | Search bar | Resolves "technical founder, Berlin, AI infra, enterprise traction, no prior VC, top-tier accelerator" in one pass over the graph | Result set + why each matched |
| **UC-6** | *Verify what the deck claims* | Analyst | Diligence stage | Each claim → external check → tier + corroboration; contradictions surfaced | Truth-gap report |
| **UC-7** | *Judge a cold-start founder* | System | No footprint found | Structured probe: async build/judgement task; artefact becomes evidence | Founder Score w/ wide, explicit interval |
| **UC-8** | *Decide* | Investor | Memo ready | Presents 3 axes unaveraged + adversarial memo + portfolio-fit check | Fund $100K / pass / probe more |
| **UC-9** | *Re-encounter a known person* | System | New application | Identity resolution → prior Founder Score loads, never reset | "3rd venture; shipped twice; score 71→78" |
| **UC-10** | *Learn which channels work* | Platform | Post-outcome | Attributes funded deals to originating channel; reweights watcher budget | Channel yield board + suggested unexplored channels |

---

## 4. Architecture

Three layers, four pipeline stages. The layers are the nouns; the stages are the verbs.

```
┌── EXPERIENCE ────────────────────────────────────────────────┐
│  Conviction queue · Founder profile · Memo view · NL search  │
│  Thesis console · Truth-gap panel · Cycle-time telemetry     │
└──────────────────────────────▲───────────────────────────────┘
┌── INTELLIGENCE ──────────────┴───────────────────────────────┐
│  Thesis Engine · Founder Score · 3-Axis Scorer · Validator   │
│  Trust Scorer · Memo Composer · Adversary · Probe Generator  │
└──────────────────────────────▲───────────────────────────────┘
┌── MEMORY ────────────────────┴───────────────────────────────┐
│  Signal ingest · Identity resolution · Claim/Evidence graph  │
│  Sourcing graph · Event log (append-only, timestamped)       │
└──────────────────────────────────────────────────────────────┘
```

**Design rule that makes the whole thing coherent:** nothing is ever overwritten. Memory is an append-only event log; every score is a *projection* over the log at a point in time. That is what makes "trend, not snapshot," "never resets," and full traceability fall out for free instead of being three separate features.

---

## 5. Component breakdown

### 5.0 Core data model

Five entity types. Getting this right is most of the Data Architecture score.

| Entity | Key idea | Lifetime |
|---|---|---|
| **Person** | The human. Carries the Founder Score. | Forever, across ventures |
| **Opportunity** | A person + an idea at a moment in time. Carries the 3-axis score. | Per venture per round |
| **Claim** | An atomic, falsifiable assertion ("ARR is $40K MRR", "founder was ML lead at X"). Carries the Trust Score. | Per assertion |
| **Evidence** | An artefact supporting or contradicting a claim, with source, tier, timestamp, URL/locator. | Immutable |
| **Signal** | A raw observation from a watcher before it is attributed to a Person. | Immutable |

```
Signal ──resolve──► Person ──►Opportunity──► Claim ◄──supports/contradicts── Evidence
                      │                        │
                 FounderScore              TrustScore
                      │                        │
                      └──────► 3-Axis Score ◄──┘
```

The separation of Person from Opportunity is the answer to FAQ-6 and it must be visible in the UI: a founder profile page that outlives any single company.

---

### 5.1 MEMORY LAYER

#### C1 — Signal Ingest / Watchers
**Purpose:** continuously convert the open web into typed Signals (P1).

| Watcher | Signal extracted | Why it's predictive |
|---|---|---|
| GitHub | New repo velocity, first-90-day commit density, stars from credible accounts, "solo → 3 contributors" transitions | Building before announcing |
| Hacker News / Show HN | Launch posts, points, comment quality, author history | Distribution instinct + taste |
| Product Hunt | Ship cadence, not just rank | Repeat shippers |
| arXiv / patents | First-author preprints in thesis sectors, affiliation transitions | Technical depth, imminent spin-out |
| Hackathons | Wins, team formation, repeat participation | The brief's own origin story |
| Accelerator / fellowship cohorts | Membership lists | High-precision, low-recall |
| University innovation labs & entrepreneur programs | Lab affiliations, incubator/venture-program cohorts, demo-day rosters, region-scoped alumni-builder lists | Selective builder communities — a structured pre-fundraise intent signal; high-precision, low-recall |
| Job-change signals | "Left FAANG, no new employer" | The clearest pre-fundraise tell there is |

**Design notes:** each watcher declares a `precision_prior` and a cost; the scheduler allocates crawl budget by learned channel yield (C6). Every signal stores `observed_at` *and* `occurred_at` — the gap is itself informative (how long was this person invisible?).

**Failure modes:** rate limits, name collisions, star-farming and other gamed signals. Mitigation: signals are never scored alone; corroboration across independent channels is required for tier promotion.

#### C2 — Identity Resolution
**Purpose:** decide that `gh:jdoe`, `Jane Doe (arXiv)`, and the deck's "Jane D., CTO" are one Person (P5).

Blocking on email/domain/handle → similarity scoring on name, affiliation, geography, co-occurrence in social graph, writing style → threshold with a **manual-merge queue** for the ambiguous middle. Store merges as reversible events, never destructive.

*This is unglamorous and it is the component that most demos skip; the persistent Founder Score is impossible without it.*

#### C3 — Claim & Evidence Graph
**Purpose:** make every downstream statement traceable to an artefact (P3, stretch goal 1).

- Deck ingestion → per-slide extraction → atomic claims with `{slide_no, bbox, text_span}` locator.
- Each claim gets: `claim_type`, `value`, `asserted_by`, `evidence[]`, `contradicted_by[]`, `trust_score`, `verification_state ∈ {unverified, corroborated, contradicted, unverifiable}`.
- Deduplication and enrichment on write; provenance tags on everything.
- **Unverifiable is a first-class state, not a failure.** "Cap table: not disclosed" is a valid, well-scored output (FAQ-9).

#### C4 — Event Log
Append-only. `(entity_id, event_type, payload, source, t)`. Scores are computed views. Enables: trend arrows on every axis, "score at time of decision" reconstruction for post-mortems, and the audit trail an LP would want.

#### C5 — Sourcing Graph
Bipartite graph of Persons ↔ Channels (programs, institutions, communities, individuals). Edges carry how a person became visible. Used for: attribution of funded deals to channels, discovery of *unexplored adjacent* channels (nodes near high-yield nodes with zero coverage), and the "who else came from here" expansion query.

#### C6 — Channel Yield Model
Learns `P(quality | channel)` from outcomes, not volume. Metric hierarchy: signals → candidates → applications → memos → funded. A channel producing 10,000 signals and zero memos gets its budget cut. Feeds the crawl scheduler in C1 and the suggestion engine in the UI. *(Stretch goal 3.)*

---

### 5.2 INTELLIGENCE LAYER

#### C7 — Thesis Engine
**Purpose:** make the fund's preferences a configurable, machine-readable object (FAQ-15).

```yaml
thesis:
  sectors:      [ai_infra, devtools, vertical_ai_health]
  stage:        [pre_seed, seed]
  geography:    [DACH, US_east, remote_eu]
  check_size:   100_000
  ownership_target: 0.05
  risk_appetite:
    single_founder_ok: true
    pre_revenue_ok: true
    regulated_markets: avoid
  hard_gates:   [no_gambling, no_defense]
  weights:      { founder: 0.5, market: 0.3, idea_market_fit: 0.2 }
```

Two distinct roles: **hard gates** (binary, applied at Screen — cheap, kills fast) and **soft weights** (applied at ranking). Multi-thesis support matters: the same candidate can be a "no" for the seed thesis and a "watch" for the pre-seed one.

#### C8 — Founder Score *(the centrepiece — P2, P5)*
Persistent, person-level, never resets, one input into the Founder axis (FAQ-6).

Four components, reported **separately**, never as a single opaque number:

| Component | Question | Example evidence |
|---|---|---|
| **Shipping** | Do they finish things and put them in front of users? | Deployed products, repo→release cadence, launch history |
| **Depth** | Do they know something rare and hard? | Papers, patents, systems built, technical writing, benchmark results |
| **Pull** | Do other people move because of them? | Team formation, credible followers, community responses, hiring |
| **Trajectory** | Is the slope positive? | 90/180/360-day deltas on the above |

```
FounderScore = w · [Shipping, Depth, Pull, Trajectory]
             ± PredictionInterval(evidence_volume, evidence_tier, recency)
```

**Non-negotiable properties:**
1. **Always paired with an interval.** Thin evidence → wide interval → the UI says "68 ± 22, low confidence" not "68." Confidence and score are different things and conflating them is how these systems lie. *(Area of Research 1.)*
2. **Credential-free by construction.** No feature may be a school name, employer brand, or investor name. Those are the network gate in disguise. They may appear in the memo as context; they may not move the score.
3. **Additive across ventures.** A failed startup that shipped raises Shipping and Trajectory. Failure with evidence of learning is positive signal.
4. **Decay.** Evidence older than ~24 months contributes at reduced weight; a 2015 star is not a 2026 builder.
5. **Credentials are context and sourcing, never score.** A top university, the region it's in, a brand-name internship, or an investor's name may appear in the memo as context and may *trigger sourcing* (candidate discovery + outreach) — but property 2 still forbids them from entering any score computation. The predictive pattern people mean by *"great school + great internship / high-usage project"* is captured by its **non-credential shadow**: membership in a selective builder community — a **university innovation lab or entrepreneur program**, observed as a *channel*, not as the school's name — corroborated by a shipped artefact or a product with real users. That compound is scoreable precisely because every leg is artefact- or cohort-observable. Two independent legs co-occurring both raise the relevant components (Shipping/Pull) and narrow the interval via the diversity term — so "came out of MIT's innovation lab and already ships to real users" scores well, while "went to MIT" alone moves the score by exactly 0.

#### C9 — Cold-Start Module *(see Section 6 — the highest-leverage component in the build)*

#### C10 — Three-Axis Scorer
Three independent scores, **never averaged** (P4, FAQ-5). Each returns `{score, confidence, trend, top_3_drivers[], top_3_risks[]}`.

| Axis | Inputs | Output |
|---|---|---|
| **Founder** | Founder Score + team composition + founder-market fit + red flags | 0–100 + trend |
| **Market** | TAM/SAM/SOM w/ stated assumptions, competitor clustering, timing, SWOT | bullish / neutral / bear + trend |
| **Idea vs. Market** | Does the wedge survive scrutiny as-is? If not, is this team strong enough to pivot? | survives / pivot-viable / dead + trend |

**Decision policy over the triple** (this is what replaces averaging):

| Founder | Market | Idea-vs-Market | Recommended action |
|---|---|---|---|
| High | Bullish | Survives | **Fund** — conviction case |
| High | Bullish | Pivot-viable | **Fund** — back the team, flag pivot thesis in memo |
| High | Bear | Any | **Pass, retain in Memory** — re-alert on this person's next venture |
| Low | Bullish | Survives | **Probe** — is the team the constraint? Run a structured probe |
| Low | Bear | Any | **Pass** |

Disagreement between axes is *displayed as a feature* ("axes disagree: founder 84 / market bear") because that disagreement is exactly the thing an investor is paid to adjudicate.

#### C11 — Validator Agent
Cross-references extracted claims against external reality: market databases, comparable rounds, public traction proxies, registry/incorporation records, internal Memory. Outputs `support | contradict | cannot_verify` with the artefact attached. Explicitly hunts for **internal inconsistency** (deck says 40 customers on slide 4, 12 logos on slide 9) — cheap, high-signal, and immediately impressive in a demo. *(Stretch goal 2.)*

#### C12 — Trust Scorer
**Per claim, not per company** (FAQ-7). Five inputs:

| Input | Meaning |
|---|---|
| **Source tier** | T0 self-asserted → T1 artefact-verifiable → T2 third-party-observable → T3 institutionally verified |
| **Corroboration** | Number of supporting evidence items |
| **Independence** | Are the sources actually independent, or three blogs quoting one press release? |
| **Recency** | Age relative to the claim's natural half-life |
| **Falsifiability** | Could this claim be checked at all? "Best-in-class UX" is unscoreable and should be marked so |

Rendered inline in the memo: every sentence carries a tier chip and a click-through to the exact slide region or URL. A memo where 60% of claims are T0 with a visible flag is *more* trustworthy — and scores better — than one that looks clean because it hid the problem.

#### C13 — Memo Composer
Produces the Appendix-1 memo. Required sections: Company snapshot, Investment hypotheses, SWOT, Problem & product, Traction & KPIs. Optional sections only if evidence exists. **Gaps are printed, never filled** ("Cap table: not disclosed"). A `padding_guard` rejects sections with no supporting evidence rather than generating filler — length is not a proxy for rigour.

#### C14 — Adversary Agent
Writes the strongest available *bear* case as a separate artefact: the three things that would have to be true for this to fail, and what evidence would settle each. Cheap to build, disproportionately convincing in a demo, and it directly serves "honest about what it does not know."

#### C15 — Reasoning Trace
Step-level chain-of-thought logging, stored structurally: `{step, inputs[], tool_calls[], intermediate_conclusion, evidence_refs[]}`. Rendered as an expandable tree next to each conclusion. *(Stretch goal 1 — the FAQ names this the single highest-leverage stretch goal, because it is the mechanism behind the Trust Score rather than a separate feature.)*

#### C16 — Multi-Attribute Query Resolver
Compound NL query → structured constraint set → hybrid retrieval (graph filters + semantic + numeric ranges) → single pass. `"technical founder, Berlin, AI infra, enterprise traction, no prior VC backing, top-tier accelerator"` must decompose into six constraints, resolve against the graph, and return matches **with per-constraint match evidence** — including which constraints were relaxed and why the result set would otherwise be empty (FAQ-12).

---

### 5.3 EXPERIENCE LAYER

*15% of score — real but the smallest slice. Notion-level approachability, Bloomberg-level depth. Build these five surfaces and nothing else.*

| Surface | Contents | The test it must pass |
|---|---|---|
| **Conviction Queue** | Ranked opportunities; 3 axes shown side by side, never merged; momentum sparkline; source channel; time-in-stage | A GP can pick tomorrow's calls in 60 seconds |
| **Founder Profile** | Person-level, spans ventures. Four score components + interval, evidence timeline, "how we found them" | Makes P5 (persistence) visible, which no competitor shows |
| **Memo View** | Sections with inline trust chips; hover → evidence; toggle → adversarial view; gap list pinned at top | A non-technical investor trusts it without asking an analyst |
| **Thesis Console** | Edit thesis → queue reorders live | Proves the engine is configurable, not hardcoded |
| **Cycle-Time Board** | First signal → decision, per stage, per deal, with SLA breaches | Proves the 24-hour claim empirically |

---

## 6. The Cold-Start Doctrine

*The brief states plainly that generic ingestion and enrichment will not score highly if this is ignored, and the FAQ returns to it twice. Treat it as the thesis of the submission, not a subsection.*

**The trap:** a founder with no GitHub, no funding, and no network scores near zero on any evidence-based system — so the system re-implements the network gate it exists to replace.

**Four mechanisms, in order of payoff:**

**M1 — Evidence tiers instead of evidence volume.**
Score on the *best* evidence available, not the *amount*. A single deployed product with real users is worth more than 200 low-quality commits. A first-time founder can reach a high Shipping score on one T1 artefact. This alone removes most of the volume bias.

**M2 — Structured probes: generate evidence rather than wait for it.** *(The strongest differentiator.)*
When the footprint is thin, don't guess — **elicit**. ECHO issues a scoped async probe: a 30–60 minute task tuned to the claimed domain (a scoping memo, a small build, three questions about their own market that only a real operator could answer), plus an async voice interview. The artefact returned is itself T1 evidence and is scored on the same axes as any other artefact.

This converts cold-start from a *data* problem into a *protocol* problem, and it is the only honest way to reach a confident decision on an unknown person in 24 hours. It is also self-evidently fair: the founder is judged on what they made this week, not who they met.

**M3 — Public-footprint modelling.** *(Area of Research 3 — the FAQ explicitly flags this as the direct lever on cold start.)*
A founder with no funding or repo history usually still has a public footprint. Extract behavioural features from writing and posting: specificity of domain language, problem-framing quality, engagement from credible accounts, consistency of interest over time, evidence of iteration in public. Then be honest about the science: state the hypothesis, propose the test (retro-cohort of known outcomes, held-out validation, base rates), report what you could and could not establish in the time available. **Documenting an honest negative result here scores better than a confident unvalidated model** — that is exactly what "an open problem, document your approach" means.

**M4 — Explicit uncertainty.** Every cold-start score ships with a wide, visible interval and a "what would move this" list naming the single cheapest piece of evidence that would most narrow it. This turns unknown founders into *actionable* unknowns rather than filtered-out ones.

---

## 7. The 24-hour clock

Not a slogan — an instrumented SLA. *(Investment Utility & Execution, 30%, explicitly rewards "instrumenting how fast and reliably an opportunity moves from first signal to decision.")*

| Stage | Budget | Blocking? | Auto-escalation on breach |
|---|---|---|---|
| Ingest + identity resolution | 5 min | no | retry, then human merge queue |
| Screen (hard gates) | 2 min | yes | — |
| 3-axis scoring | 15 min | yes | proceed with reduced confidence, flagged |
| Diligence / verification | 2–6 h | partially | proceed with unverified claims explicitly marked |
| Probe (cold start only) | up to 12 h | yes for that path | decision without probe = wider interval, flagged |
| Memo + adversarial | 20 min | yes | — |
| Human decision | 1 h | yes | — |

Every timestamp goes to the event log. The dashboard shows p50/p90 first-signal-to-decision and the % of decisions inside 24h. **Demo this number.** It is the most falsifiable claim in the brief and the easiest one to actually prove.

---

## 8. Mapping to evaluation criteria

| Criterion | Weight | Components that earn it | What to demo |
|---|---|---|---|
| Data Architecture & Intelligence | 30% | C1–C6, C9 | Live watchers → identity resolution merging two aliases → cold-start doctrine, stated explicitly |
| Intelligent Analysis & Trust | 25% | C10–C15 | A memo where a contradiction is caught, and a claim marked "cannot verify" |
| Investment Utility & Execution | 30% | C7, C10 decision policy, C13, Section 7 | A signable memo + the cycle-time board |
| User Experience & Design | 15% | Section 5.3 | Conviction Queue → Founder Profile → Memo in three clicks |

**Build order under time pressure** (data + reasoning = 55%, protect them first, per FAQ-14):

1. Data model + event log (C0/C4) — everything else is downstream of this
2. Two or three real watchers + identity resolution (C1, C2) — sourcing is the priority pillar
3. Claim/evidence graph + Trust Scorer (C3, C12)
4. Founder Score with intervals + cold-start doctrine (C8, C9)
5. 3-axis scorer + decision policy (C10)
6. Memo + reasoning trace (C13, C15)
7. Conviction Queue + Founder Profile + Memo View (UI)
8. Validator, Adversary, channel yield (C11, C14, C6)

**Deliberately out of scope** (the brief says so): portfolio monitoring, follow-on, fund ops, exit, LP reporting. Don't build UI for them.

---

## 9. Risks and open questions

| Risk | Mitigation |
|---|---|
| **Gaming** — once a Founder Score exists, people optimise for it | Weight T2/T3 corroborated evidence over self-generated; anomaly-detect star/commit farming; keep exact weights private, keep the *reasoning* public |
| **Bias laundering** — a "meritocratic" score that encodes the same old proxies | Credential-free feature policy; audit score distributions by geography, institution, and first-time-founder status; publish the audit |
| **Hallucinated diligence** | No claim reaches the memo without an evidence ref or an explicit "unverifiable" tag; Validator as independent second pass |
| **Privacy** | Public artefacts only; clear provenance display; deletion path; probes are consented by definition |
| **Cold outreach at scale becomes spam** | Outreach must cite the specific artefact; volume caps per channel; measure reply rate as a channel-quality signal, not just conversion |
| **Over-collection** | Deck + company name is the whole application. Every extra field must justify itself against the 24-hour decision (FAQ-4) |

**Genuinely open, worth documenting if attempted:** can prediction intervals be built around soft-skill assessments like resilience or founder-market fit? Where is the data-quality/volume cutoff at which more collection reduces decision quality? How much do public footprints actually predict founder success — and what test design would settle it?

---

*Build the data layer. Build the reasoning layer. Build the experience. Build the infrastructure that gives exceptional founders the capital to begin.*
