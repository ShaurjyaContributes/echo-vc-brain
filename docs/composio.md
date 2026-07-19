# Composio in ECHO — study, analysis, and integration

## What Composio is
[Composio](https://composio.dev) is a tool-integration layer for AI agents. It provides:

- **1000+ pre-authenticated toolkits** — GitHub, Gmail, LinkedIn, Slack, web search, CRMs, etc., each with LLM-friendly schemas and error handling.
- **Managed auth** — OAuth / API-key / JWT with automatic token refresh, per-user sessions (`composio.create(user_id=…)`), so ECHO never stores raw third-party credentials.
- **Meta-tools** — `COMPOSIO_SEARCH_TOOLS` (agent discovers the right tool at runtime) and `COMPOSIO_MULTI_EXECUTE_TOOL` (concurrent execution) so we don't stuff hundreds of tool defs into the prompt.
- **A hosted MCP endpoint** per session — point Claude/Cursor/any MCP client at `session.mcp.url`.
- **A sandbox/workbench** for agents that need to run code.

Minimal Python shape:
```python
from composio import Composio
composio = Composio(api_key=…)
session  = composio.create(user_id="echo-fund")     # per-fund session
composio.tools.execute(tool="GMAIL_SEND_EMAIL", user_id="echo-fund", arguments={…})
```

## Why it matters for ECHO's "proper reasoning"
ECHO's reasoning is deliberately *evidence-first* — the score is a projection over graded
evidence, and no LLM writes a number. The weak point today is that the agents can only reason
over evidence we *already ingested*. Composio turns the reasoners into agents that can **act to
gather and verify evidence**, and lets the fund **act on the decision** (outreach). Three places:

| ECHO capability | Composio toolkit(s) | What "proper reasoning" gains |
|---|---|---|
| **Enrichment** — flesh out a thin founder | `GITHUB_*`, `LINKEDIN_*`, web search | Real bio, employer history, follower graph → richer, credential-blind features |
| **Claim verification** (ValidatorAgent phase 3) | `COMPOSIO_SEARCH_*`, registry/news tools | Corroborate deck/footprint claims against external reality instead of guessing |
| **Outreach** — contact a founder | `GMAIL_SEND_EMAIL`, `LINKEDIN_SEND_MESSAGE` | Actually send the artefact-citing message the OutreachWriter drafts, with managed auth |

Because Composio manages auth per user session, the same code serves multiple funds without
ECHO holding anyone's Gmail/LinkedIn tokens — important for the privacy posture in the spec.

## How ECHO integrates it (`echo/tools/composio_tools.py`)
A single seam with two implementations, selected by whether `COMPOSIO_API_KEY` is set:

- **`ComposioTools`** (key present) — real calls via `composio.tools.execute(...)`. Every method
  returns a `ToolResult(ok, live=True, data)`; failures (e.g. a toolkit not yet auth-connected)
  return `ok=False` rather than raising, so a missing connection never breaks a run.
- **`MockTools`** (no key) — deterministic, clearly-labelled stand-ins (`live=False`,
  `note="simulated — lock in COMPOSIO_API_KEY…"`). The product is fully functional now; it turns
  real the moment the key + toolkit auth are connected. The UI badges `live=False` results.

`get_tools()` picks the right one. Current methods: `enrich_founder`, `verify_claim`, `send_email`.

## Fabricate-with-a-hook (per the requirement)
Every external capability that isn't live yet follows the same pattern — a real code path gated
on an env key, with a labelled simulated fallback so nothing looks broken:

| Capability | Env key to lock in | Live path | Simulated fallback |
|---|---|---|---|
| LLM reasoning | `ANTHROPIC_API_KEY` | ✅ live now | canned (demo) |
| Founder discovery | `GITHUB_TOKEN` (raises rate limit) | ✅ live (GitHub/HN/arXiv) | — |
| Tools / outreach / verify | `COMPOSIO_API_KEY` | `ComposioTools` | `MockTools` |
| Market data (TAM, competitors) | `MARKET_DATA_API_KEY` | provider hook in `tools/market.py` | deterministic simulated snapshot |

`GET /api/config` reports `{llm_live, composio_live, market_live, github_token}` so the UI can
badge exactly what's live vs simulated.

## What to wire next (roadmap, not yet built)
1. **ValidatorAgent phase 3** → route `external corroboration` through `tools.verify_claim` so
   claim verification uses real web/registry lookups (the biggest reasoning upgrade).
2. **Enrichment on ingest** → `tools.enrich_founder` to add non-credential features (follower
   graph, shipped-artefact detail) to cold-start founders before a probe is needed.
3. **Outreach send** → already drafted + wired to `tools.send_email`; connect the Gmail/LinkedIn
   toolkit auth in the Composio dashboard to send for real.
4. **MCP mode** → expose `session.mcp.url` so ECHO's reasoners can also be driven from any MCP
   client.

## To go live
1. Create a Composio account, get an API key, connect the GitHub/Gmail/LinkedIn toolkits.
2. Put `COMPOSIO_API_KEY=…` (and optionally `ECHO_COMPOSIO_USER=…`, `MARKET_DATA_API_KEY=…`) in `.env`.
3. Restart the API — `get_tools()` now returns `ComposioTools`, `/api/config` shows `composio_live:true`,
   and the UI drops the "simulated" badges. No other code changes.
