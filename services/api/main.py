"""ECHO API — M1 walking-skeleton slice: apply a deck -> extract+trust-score claims
-> founder score with interval -> fetch the dossier.

ponytail: the store is an in-memory dict for M1 so the spine is verifiable without a
database. It is replaced by the Postgres append-only event log in the data-layer
increment — the /api paths and response shapes stay the same, only the store swaps.
"""

from uuid import UUID, uuid4

from fastapi import Depends, FastAPI, HTTPException
from pydantic import BaseModel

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
from echo.pipeline.probe import issue_probe, submit_probe
from echo.pipeline.screen import run_screening
from echo.retrieval.hybrid import search_persons
from echo.scoring.founder import score_founder
from echo.scoring.trust import score_trust
from echo.watchers import ArxivWatcher, CohortWatcher, GitHubWatcher, HackerNewsWatcher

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
    # Runtime: real client, reads ANTHROPIC_API_KEY from env. Overridden in tests.
    return AnthropicClient()


app = FastAPI(title="ECHO API", version="0.1.0-m1")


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
        "ventures": ventures_for(_EVENTS, person_id),
        "channels": channels_for(_EVENTS, person_id),
    }


@app.get("/api/identity/queue")
def identity_queue() -> dict:
    return {"items": [{"person_id": pid, "candidates": cands} for pid, cands in _REVIEW.items]}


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


@app.post("/api/query")
def query(body: QueryBody, client: LLMClient = Depends(get_client)) -> dict:
    constraints: ConstraintSet = plan_query(body.q, client)
    result = search_persons(constraints, _EVENTS, _INDEX, datetime.now(timezone.utc))
    return {"constraints": constraints.model_dump(), **result}


@app.get("/api/runs/{run_id}/trace")
def run_trace(run_id: str) -> dict:
    steps = get_trace(run_id)
    if steps is None:
        raise HTTPException(status_code=404, detail="unknown run")
    return {"run_id": run_id, "steps": [s.model_dump() for s in steps]}
