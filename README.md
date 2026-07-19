# ECHO — the VC brain

**Founder credit-scoring and contradiction-checked investment decisions in under 24 hours.**

ECHO scores the *person*, not the pitch. A Founder Score follows a founder across
every venture and never resets. Each opportunity is screened on three independent
axes — **Founder**, **Market**, and **Idea-vs-Market** — that are deliberately kept
apart, because the disagreement between them is what an investor is paid to
adjudicate. Every score carries a confidence interval and cites the evidence
(tiered T0→T3) behind it.

---

## What's inside

- **Conviction Queue** — every tracked founder, ranked by conviction, scored across ventures.
- **Founder dossier** — sub-scores (shipping · depth · pull · trajectory), a live
  investment memo with **SWOT**, bull/bear toggle, disclosure-gap list, and an
  adversarial bear-case with what-would-settle-it conditions.
- **Evidence-cited reasoning** — every axis lists its drivers and risks, each tagged
  with the evidence tier it rests on.
- **Cold-start probes** — for thin-evidence founders, issue a time-boxed, anti-LLM
  work sample that returns as first-party evidence.
- **Outreach** — draft a cited, personalised message and (with Composio) send it.
- **Channel Yield** — sourcing budget that follows *outcomes*, not volume.
- **Cycle Time** — the 24-hour decision SLA, measured and distributed, not asserted.

---

## Architecture

| Layer | Stack | Location |
|-------|-------|----------|
| Scoring core + agents | Python 3.12+, Pydantic | `echo/` |
| API | FastAPI + Uvicorn | `services/api/` |
| Web UI | Next.js 15 (App Router), zero chart deps | `apps/web/` |
| Local infra (optional) | Postgres · Redis · MinIO | `infra/docker-compose.yml` |

The API runs on an in-memory event store out of the box — no database required to
demo the full product. The `/api/*` paths and response shapes are stable; the
Postgres event log swaps in behind them without touching the frontend.

---

## Quickstart

### 1. Get your API keys

ECHO runs with **zero keys** (deterministic fallbacks), but for the full live
product set the keys below. See the complete list and how to obtain each in
[API keys](#api-keys).

```bash
cp .env.example .env      # then edit .env and paste your keys
```

At minimum, set `ANTHROPIC_API_KEY` for live analysis.

### 2. Backend (FastAPI)

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[api,dev]"
uvicorn services.api.main:app --host 127.0.0.1 --port 8000 --env-file .env
```

The API is now at http://localhost:8000 (docs at `/docs`). `ECHO_SEED=1` (default in
`.env.example`) populates demo founders and boards on startup.

### 3. Frontend (Next.js)

```bash
cd apps/web
npm install
npm run dev
```

Open **http://localhost:3000**.

---

## API keys

Copy `.env.example` → `.env` and fill in what you need. Everything is optional
except Anthropic (and even that has a canned fallback).

| Key | Required? | Unlocks | Where to get it |
|-----|-----------|---------|-----------------|
| `ANTHROPIC_API_KEY` | **Recommended** | Live memos, three-axis screening, SWOT, bear-case, outreach drafts, probe grading. Falls back to deterministic canned responses if unset. | https://console.anthropic.com/settings/keys |
| `GITHUB_TOKEN` | Optional | Raises the GitHub discovery rate limit (60 → 5,000 req/hr) for live founder sourcing. Read-only public, no scopes. | https://github.com/settings/tokens |
| `COMPOSIO_API_KEY` + `ECHO_COMPOSIO_USER` | Optional | Real outreach send (Gmail / LinkedIn) and web-search enrichment. Without it, outreach is drafted and the send is stubbed. | https://app.composio.dev |
| `MARKET_DATA_API_KEY` | Optional | Live TAM / growth / competitor figures instead of a stable per-sector snapshot. | Your market-intelligence provider |

**Model / runtime tuning** (sensible defaults; override only if needed):

| Var | Default | Purpose |
|-----|---------|---------|
| `ECHO_MODEL_FAST` | `claude-haiku-4-5-20251001` | Fast path (extraction, drafts) |
| `ECHO_MODEL_DEEP` | `claude-sonnet-4-6` | Deep reasoning (memos, screening) |
| `ECHO_SEED` | `1` | Seed demo data on startup |
| `ECHO_DEMO` | unset | Force canned responses even with a key present |
| `ECHO_COLDSTART_THRESHOLD` | `1.2` | Evidence level below which a cold-start probe is offered |
| `NEXT_PUBLIC_API_BASE` | `http://localhost:8000` | Where the UI reaches the API |

> **Verify a key is live:** open any founder → **Generate memo**. `GET /api/config`
> also reports which capabilities are running live.

---

## Tests

```bash
source .venv/bin/activate
pytest -q          # 124 tests: scoring, decision policy, identity, credential-blindness, live sources
```

---

## Optional: local data infra

Not needed for the demo (the API uses an in-memory store). To bring up the
production substrate:

```bash
docker compose -f infra/docker-compose.yml up -d   # Postgres (pgvector) · Redis · MinIO
```

---

## Project layout

```
echo/           scoring core, agents, retrieval, watchers, tools
services/api/   FastAPI app (main.py)
apps/web/       Next.js UI (App Router)
tests/          pytest suite
infra/          docker-compose for local data services
docs/           integration notes (e.g. Composio)
```
