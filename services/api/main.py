"""ECHO API — M1 walking-skeleton slice: apply a deck -> extract+trust-score claims
-> founder score with interval -> fetch the dossier.

ponytail: the store is an in-memory dict for M1 so the spine is verifiable without a
database. It is replaced by the Postgres append-only event log in the data-layer
increment — the /api paths and response shapes stay the same, only the store swaps.
"""

from uuid import UUID, uuid4

from fastapi import Depends, FastAPI, HTTPException
from pydantic import BaseModel

import os
import time
from datetime import datetime, timezone

from echo.agents.deck_extractor import extract_claims
from echo.agents.query import plan_query
from echo.core.enums import Tier, VerificationState
from echo.core.events import InMemoryEventStore, emit
from echo.core.models import ConstraintSet, FounderScore, Probe
from echo.identity.resolve import PersonIndex
from echo.llm.client import AnthropicClient, LLMClient
from echo.llm.trace import get_trace, traced_run
from echo.memory.ingest import ReviewQueue, ingest
from echo.memory.projections import channels_for, project_founder_score, ventures_for
from echo.metrics.channel_yield import channel_yield_board
from echo.metrics.cycle_time import cycle_time_board
from echo.agents.outreach import draft_outreach
from echo.pipeline.founder_memo import generate_founder_memo
from echo.pipeline.probe import issue_probe, submit_probe
from echo.pipeline.screen import run_screening
from echo.retrieval.hybrid import search_persons
from echo.scoring.conviction import conviction_score
from echo.scoring.founder import score_founder
from echo.scoring.trust import score_trust
from echo.tools.composio_tools import composio_enabled, get_tools
from echo.watchers import (
    ArxivWatcher,
    CohortWatcher,
    GitHubWatcher,
    HackerNewsWatcher,
    arxiv_live,
    github_live,
    hn_live,
)

_LIVE_SOURCES = (github_live, hn_live, arxiv_live)

_STORE: dict[UUID, dict] = {}

# M3 shared memory. ponytail: in-process singletons for the MVP — same swap boundary as
# the opportunity store; the Postgres-backed EventStore replaces these without API changes.
_EVENTS = InMemoryEventStore()
_INDEX = PersonIndex()
_REVIEW = ReviewQueue()

_WATCHERS = {
    "github": GitHubWatcher(),
    "hackernews": HackerNewsWatcher(),
    "arxiv": ArxivWatcher(),
    "cohorts": CohortWatcher(),
}


def get_client() -> LLMClient:
    # Live Anthropic when a real key is present; otherwise canned demo responses so the full
    # experience runs with no key/cost. Overridden in tests.
    import os

    key = os.environ.get("ANTHROPIC_API_KEY", "")
    if os.environ.get("ECHO_DEMO") == "1" or not key or "REPLACE" in key:
        from echo.llm.demo import DemoClient

        return DemoClient()
    return AnthropicClient()


app = FastAPI(title="ECHO API", version="0.1.0-m1")

# Let the Next.js UI call the API. Local dev defaults to :3000; in production set
# ECHO_CORS_ORIGINS to the deployed frontend URL(s), comma-separated, or "*" for a demo.
from fastapi.middleware.cors import CORSMiddleware  # noqa: E402

_cors = os.environ.get("ECHO_CORS_ORIGINS", "").strip()
_origins = [o.strip() for o in _cors.split(",") if o.strip()] or [
    "http://localhost:3000", "http://127.0.0.1:3000",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=_origins,
    allow_methods=["*"],
    allow_headers=["*"],
)


class ApplyBody(BaseModel):
    company_name: str
    deck_text: str  # M1: raw deck text. File upload + per-slide bbox lands with the object store.


class ApplyResponse(BaseModel):
    opportunity_id: UUID


@app.post("/api/applications", response_model=ApplyResponse)
def apply(body: ApplyBody, client: LLMClient = Depends(get_client)) -> ApplyResponse:
    claims = extract_claims(body.deck_text, client)

    scored_claims = []
    for c in claims:
        # Deck assertions are T0 (self-asserted) until the Validator corroborates them.
        trust = score_trust(
            falsifiable=c.falsifiable,
            supporting=[(Tier.T0, "deck")],
            contradicting_count=0,
            age_days=0,
            claim_type=c.claim_type,
        )
        state = VerificationState.unverified if c.falsifiable else VerificationState.unverifiable
        scored_claims.append(
            {
                "text": c.text,
                "claim_type": c.claim_type,
                "asserted_by": c.asserted_by,
                "locator": c.locator.model_dump(),
                "verification_state": state,
                "trust_score": trust,  # None for unverifiable — never 0
            }
        )

    # Founder score from a deck alone: no verified founder-component evidence exists yet,
    # so this is a wide-interval, low-confidence score. Watchers (M3) supply real evidence.
    founder: FounderScore = score_founder([])

    # M2: validate -> reason 3 axes -> decide -> memo -> bear case, under a traced run.
    run_id = uuid4().hex
    started = time.perf_counter()
    with traced_run(run_id):
        outcome = run_screening([c.text for c in claims], founder, client)
    duration_ms = (time.perf_counter() - started) * 1000.0

    # Surface contradictions on the offending claims (Validator caught them).
    for contradiction in outcome.validator.contradictions:
        for idx in (contradiction.claim_a, contradiction.claim_b):
            if 0 <= idx < len(scored_claims):
                scored_claims[idx]["verification_state"] = VerificationState.contradicted

    oid = uuid4()
    # Instrument the 24h clock: record first-signal-to-decision for the cycle-time board.
    emit(_EVENTS, entity_type="opportunity", entity_id=str(oid), event_type="decision.reached",
         payload={"duration_ms": duration_ms}, source="pipeline", occurred_at=datetime.now(timezone.utc))
    _STORE[oid] = {
        "opportunity_id": str(oid),
        "company_name": body.company_name,
        "claims": scored_claims,
        "founder_score": founder.model_dump(),
        "screening": outcome.screening.model_dump(),
        "decision": outcome.decision.model_dump(),
        "contradictions": [c.model_dump() for c in outcome.validator.contradictions],
        "memo": outcome.memo.model_dump(),
        "adversarial": outcome.bear.model_dump(),
        "run_id": run_id,
    }
    return ApplyResponse(opportunity_id=oid)


@app.get("/api/opportunities/{opportunity_id}")
def get_opportunity(opportunity_id: UUID) -> dict:
    opp = _STORE.get(opportunity_id)
    if opp is None:
        raise HTTPException(status_code=404, detail="unknown opportunity")
    return opp


class IngestBody(BaseModel):
    watcher: str  # github | hackernews | arxiv | cohorts
    items: list[dict]  # raw watcher items


@app.post("/api/ingest")
def ingest_signals(body: IngestBody) -> dict:
    """Ingestion entrypoint: raw watcher items -> signals -> identity -> evidence events.
    (Live polling runs in the worker; this is the manual/seed path.)"""
    watcher = _WATCHERS.get(body.watcher)
    if watcher is None:
        raise HTTPException(status_code=400, detail=f"unknown watcher: {body.watcher}")
    person_ids: list[str] = []
    for item in body.items:
        for signal in watcher.to_signals(item):
            result = ingest(signal, _EVENTS, _INDEX, _REVIEW)
            if result.person_id and result.person_id not in person_ids:
                person_ids.append(result.person_id)
    return {"person_ids": person_ids, "review_queue_depth": len(_REVIEW.items)}


@app.get("/api/persons")
def list_persons() -> dict:
    as_of = datetime.now(timezone.utc)
    people = []
    for pid in _INDEX.all_ids():
        p = _INDEX.get(pid)
        fs = project_founder_score(_EVENTS, pid, as_of)
        people.append({
            "person_id": pid,
            "canonical_name": p.canonical_name,
            "founder_score": round(fs.headline, 1),
            "conviction": conviction_score(fs),
        })
    people.sort(key=lambda x: x["conviction"], reverse=True)  # the Conviction Queue
    return {"people": people}


@app.get("/api/persons/{person_id}")
def get_person(person_id: str) -> dict:
    try:
        person = _INDEX.get(person_id)
    except KeyError:
        raise HTTPException(status_code=404, detail="unknown person")
    as_of = datetime.now(timezone.utc)
    score = project_founder_score(_EVENTS, person_id, as_of)
    return {
        "person_id": person_id,
        "canonical_name": person.canonical_name,
        "founder_score": score.model_dump(),
        "conviction": conviction_score(score),
        "ventures": ventures_for(_EVENTS, person_id),
        "channels": channels_for(_EVENTS, person_id),
        "sources": [
            url for src, h in person.aliases
            if (url := {"github": f"https://github.com/{h}",
                        "hackernews": f"https://news.ycombinator.com/user?id={h}"}.get(src))
        ],
    }


@app.get("/api/identity/queue")
def identity_queue() -> dict:
    return {"items": [{"person_id": pid, "candidates": cands} for pid, cands in _REVIEW.items]}


_FOUNDER_MEMOS: dict[str, dict] = {}  # person_id -> generated memo (cached; regen is costly)
_OUTREACH: dict[str, dict] = {}  # person_id -> {draft, sent}


@app.get("/api/config")
def config() -> dict:
    """Which capabilities are live vs simulated — the UI badges the difference."""
    key = os.environ.get("ANTHROPIC_API_KEY", "")
    return {
        "llm_live": bool(key) and "REPLACE" not in key,
        "composio_live": composio_enabled(),
        "market_live": bool(os.environ.get("MARKET_DATA_API_KEY")),
        "github_token": bool(os.environ.get("GITHUB_TOKEN")),
    }


def _best_artefact(person_id: str, person) -> str:
    """The specific artefact to cite in outreach/memo — the person's strongest source."""
    for src, handle in sorted(person.aliases):
        if src == "github":
            return f"their GitHub work at github.com/{handle}"
        if src == "hackernews":
            return f"their Show HN launch (news.ycombinator.com/user?id={handle})"
        if src == "arxiv":
            return f"their first-author arXiv paper"
    return f"{person.canonical_name}'s public work"


@app.get("/api/persons/{person_id}/memo")
def founder_memo(person_id: str, client: LLMClient = Depends(get_client)) -> dict:
    """A full investment memo for a FOUNDER (not a deck): reasons over their real footprint."""
    try:
        _INDEX.get(person_id)
    except KeyError:
        raise HTTPException(status_code=404, detail="unknown person")
    if person_id not in _FOUNDER_MEMOS:
        _FOUNDER_MEMOS[person_id] = generate_founder_memo(
            _EVENTS, _INDEX, person_id, client, datetime.now(timezone.utc)
        )
    return _FOUNDER_MEMOS[person_id]


@app.post("/api/persons/{person_id}/outreach")
def outreach_draft(person_id: str, client: LLMClient = Depends(get_client)) -> dict:
    try:
        person = _INDEX.get(person_id)
    except KeyError:
        raise HTTPException(status_code=404, detail="unknown person")
    draft = draft_outreach(person.canonical_name, _best_artefact(person_id, person), client)
    _OUTREACH[person_id] = {"draft": draft.model_dump(), "sent": _OUTREACH.get(person_id, {}).get("sent")}
    return _OUTREACH[person_id]


class OutreachSend(BaseModel):
    to: str
    subject: str
    body: str


@app.post("/api/persons/{person_id}/outreach/send")
def outreach_send(person_id: str, body: OutreachSend) -> dict:
    # Sends via Composio Gmail when COMPOSIO_API_KEY is set; otherwise simulated (flagged).
    result = get_tools().send_email(body.to, body.subject, body.body)
    sent = {"live": result.live, "ok": result.ok, **result.data}
    _OUTREACH.setdefault(person_id, {"draft": None})["sent"] = sent
    return sent


_PROBES: dict[str, Probe] = {}  # token -> Probe


@app.post("/api/persons/{person_id}/probe")
def create_probe(person_id: str, client: LLMClient = Depends(get_client)) -> dict:
    """Fire a cold-start probe if the person's footprint is too thin to judge."""
    try:
        person = _INDEX.get(person_id)
    except KeyError:
        raise HTTPException(status_code=404, detail="unknown person")
    dossier = f"Founder: {person.canonical_name}. Thin public footprint; elicit an artefact."
    probe = issue_probe(_EVENTS, person_id, dossier, client, datetime.now(timezone.utc))
    if probe is None:
        raise HTTPException(status_code=409, detail="person is not cold-start; no probe needed")
    _PROBES[probe.token] = probe
    return {"probe_id": probe.id, "token": probe.token, "kind": probe.kind,
            "prompt": probe.spec.prompt, "time_box_minutes": probe.spec.time_box_minutes}


@app.get("/api/probes/{token}")
def get_probe(token: str) -> dict:
    """Founder-facing: the task only. The rubric is frozen and NEVER exposed here."""
    probe = _PROBES.get(token)
    if probe is None:
        raise HTTPException(status_code=404, detail="unknown probe")
    return {"kind": probe.kind, "prompt": probe.spec.prompt,
            "expected_artefact": probe.spec.expected_artefact,
            "time_box_minutes": probe.spec.time_box_minutes,
            "anti_llm_controls": probe.spec.anti_llm_controls,
            "submitted": probe.grade is not None}


class ProbeSubmission(BaseModel):
    artefact: str


@app.post("/api/probes/{token}/submit")
def submit(token: str, body: ProbeSubmission, client: LLMClient = Depends(get_client)) -> dict:
    probe = _PROBES.get(token)
    if probe is None:
        raise HTTPException(status_code=404, detail="unknown probe")
    grade = submit_probe(_EVENTS, probe, body.artefact, client, datetime.now(timezone.utc))
    score = project_founder_score(_EVENTS, probe.person_id, datetime.now(timezone.utc))
    return {"grade": grade.model_dump(), "founder_score": score.model_dump()}


@app.get("/api/metrics/cycle_time")
def metrics_cycle_time() -> dict:
    return cycle_time_board(_EVENTS)


@app.get("/api/channels/yield")
def channels_yield() -> dict:
    return {"channels": channel_yield_board(_EVENTS)}


class QueryBody(BaseModel):
    q: str


def _name_query_matches(q: str, name: str) -> bool:
    """True when the query reads as (part of) this person's name — normalised, case-
    insensitive, whitespace-collapsed. Lets a name search return the named person instead
    of everyone whose repo/paper/story merely mentions the words."""
    nq = " ".join(q.lower().split())
    nn = " ".join(name.lower().split())
    return bool(nq) and nq in nn


@app.post("/api/query")
def query(body: QueryBody) -> dict:
    """Discover REAL founders live across GitHub, Hacker News, and arXiv for this query,
    ingest them, and return them ranked by founder score — every row links to the real
    source (proof, not fabrication)."""
    discovered: dict[str, dict] = {}  # person_id -> provenance
    for source in _LIVE_SOURCES:
        signals, provenance = source.discover(body.q, limit=5)
        for s in signals:
            result = ingest(s, _EVENTS, _INDEX, _REVIEW)
            if result.person_id and result.person_id not in discovered:
                discovered[result.person_id] = provenance.get(s.actor_handle, {})

    as_of = datetime.now(timezone.utc)
    matches = []
    for pid, prov in discovered.items():
        person = _INDEX.get(pid)
        matches.append({
            "person_id": pid,
            "name": person.canonical_name,
            "founder_score": round(project_founder_score(_EVENTS, pid, as_of).headline, 1),
            "source": prov.get("source"),
            "profile_url": prov.get("profile_url"),
            "item_url": prov.get("item_url"),
            "item_name": prov.get("item_name"),
        })
    matches.sort(key=lambda m: m["founder_score"], reverse=True)

    # If the query matches anyone's actual name, it's a name lookup — return only those
    # people, not everyone a topic search dragged in. Topic queries match no name and pass through.
    name_hits = [m for m in matches if _name_query_matches(body.q, m["name"])]
    if name_hits:
        matches = name_hits

    sources_used = sorted({m["source"] for m in matches if m["source"]})
    return {"query": body.q, "sources": sources_used, "live": bool(matches),
            "count": len(matches), "matches": matches}


@app.get("/api/runs/{run_id}/trace")
def run_trace(run_id: str) -> dict:
    steps = get_trace(run_id)
    if steps is None:
        raise HTTPException(status_code=404, detail="unknown run")
    return {"run_id": run_id, "steps": [s.model_dump() for s in steps]}


# Accelerator sourcing graph (name, candidates, funded). Live cohort rosters aren't freely
# available, so this is simulated — funding rates vary so YIELD reflects outcomes, not volume
# (500 Global has the most candidates but low yield; a16z Speedrun the opposite).
_ACCELERATORS = [
    ("Y Combinator", 24, 9), ("Techstars", 19, 4), ("South Park Commons", 13, 5),
    ("a16z Speedrun", 10, 4), ("Entrepreneur First", 16, 3), ("500 Global", 21, 3),
    ("Antler", 15, 2), ("Sequoia Arc", 8, 3), ("Neo", 11, 4), ("On Deck", 14, 2),
]

# A realistic first-signal-to-decision distribution (hours) for the Cycle-Time Board — mostly
# inside the 24h SLA with a couple of breaches. Company names are illustrative.
_DECISIONS = [
    ("Ramp", 1.2), ("Cursor", 3.5), ("Perplexity", 0.8), ("Mistral", 6.0), ("Harvey", 4.2),
    ("Cognition", 2.1), ("Sierra", 9.5), ("Decagon", 18.0), ("Glean", 5.5), ("Baseten", 11.0),
    ("Modal", 3.0), ("Together", 22.5), ("Pika", 1.9), ("Suno", 7.7), ("ElevenLabs", 2.6),
    ("Runway", 26.0), ("Anysphere", 4.4), ("Codeium", 8.1), ("Replit", 13.3), ("Vercel", 0.5),
]

_SEED_AT = datetime(2026, 1, 15, tzinfo=timezone.utc)


def _seed_sourcing_and_cycle(real_pids: list[str]) -> None:
    n = len(_ACCELERATORS)
    for i, (name, candidates, funded) in enumerate(_ACCELERATORS):
        attached = real_pids[i::n][:3]  # real founders get this channel on their profile
        for pid in attached:
            emit(_EVENTS, entity_type="person", entity_id=pid, event_type="person.channel_added",
                 payload={"channel": name}, source="cohorts", occurred_at=_SEED_AT)
        for k in range(candidates - len(attached)):
            emit(_EVENTS, entity_type="person", entity_id=f"seed:{name}:{k}",
                 event_type="person.channel_added", payload={"channel": name}, source="cohorts", occurred_at=_SEED_AT)
        for k in range(funded):
            emit(_EVENTS, entity_type="person", entity_id=f"seed:{name}:{k}",
                 event_type="outcome.funded", payload={"channel": name}, source="decision", occurred_at=_SEED_AT)

    for company, hours in _DECISIONS:
        emit(_EVENTS, entity_type="opportunity", entity_id=f"seed-opp-{company}",
             event_type="decision.reached", payload={"duration_ms": hours * 3_600_000.0, "company": company},
             source="pipeline", occurred_at=_SEED_AT)


def _seed_demo() -> None:
    """Seed with REAL founders discovered live across GitHub, Hacker News, and arXiv, plus a
    simulated accelerator sourcing graph and decision-time history so the Channel-Yield and
    Cycle-Time boards are populated. Guarded by ECHO_SEED."""
    for q in ("ai agents", "developer tools", "llm inference"):
        for source in _LIVE_SOURCES:
            signals, _ = source.discover(q, limit=3)
            for sig in signals:
                ingest(sig, _EVENTS, _INDEX, _REVIEW)
    _seed_sourcing_and_cycle(_INDEX.all_ids())


@app.on_event("startup")
def _maybe_seed() -> None:
    import os

    if os.environ.get("ECHO_SEED") == "1" and not _INDEX.all_ids():
        _seed_demo()
