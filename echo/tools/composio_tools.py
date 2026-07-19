"""Composio tool layer — the substrate for tool-augmented reasoning + outreach.

Composio (https://composio.dev) gives agents 1000+ pre-authenticated toolkits (web search,
GitHub, Gmail, LinkedIn, …) with managed OAuth/API-key auth and per-user sessions. ECHO uses
it so its agents can *act*: enrich a founder, verify a claim against the web, and send
outreach — not just emit text.

Fabricate-with-a-hook: when COMPOSIO_API_KEY is set we call Composio for real; otherwise a
deterministic mock stands in (every result is flagged `live=False`), so the product is fully
functional today and turns real the moment the key + toolkit auth are locked in.

Live SDK shape (per docs):
    from composio import Composio
    composio = Composio(api_key=...)
    session = composio.create(user_id=...)          # per-fund session
    composio.tools.execute(tool="GMAIL_SEND_EMAIL", user_id=..., arguments={...})
"""

import os
from dataclasses import dataclass


@dataclass
class ToolResult:
    ok: bool
    live: bool  # True only if a real Composio call ran; False = simulated/fabricated
    data: dict


class MockTools:
    """Deterministic stand-in used until COMPOSIO_API_KEY is set. Clearly labels itself."""

    live = False
    _NOTE = "simulated — lock in COMPOSIO_API_KEY + toolkit auth to go live"

    def enrich_founder(self, handle: str, source: str) -> ToolResult:
        return ToolResult(True, False, {
            "summary": f"{handle} is an active builder on {source}.",
            "note": self._NOTE,
        })

    def verify_claim(self, text: str) -> ToolResult:
        return ToolResult(True, False, {"verdict": "cannot_verify", "note": self._NOTE})

    def send_email(self, to: str, subject: str, body: str) -> ToolResult:
        return ToolResult(True, False, {"status": "simulated_sent", "to": to, "note": self._NOTE})


class ComposioTools:
    """Real Composio-backed tools. Any failure returns ok=False (live=True) rather than raising."""

    live = True

    def __init__(self, api_key: str, user_id: str):
        from composio import Composio  # guarded: only imported when a key is present

        self._composio = Composio(api_key=api_key)
        self._composio.create(user_id=user_id)  # establish the per-fund session
        self._user = user_id

    def _execute(self, tool: str, arguments: dict) -> ToolResult:
        try:
            res = self._composio.tools.execute(tool=tool, user_id=self._user, arguments=arguments)
            return ToolResult(True, True, {"result": res})
        except Exception as e:  # auth not connected / tool missing — surfaced, not fatal
            return ToolResult(False, True, {"error": str(e)})

    def enrich_founder(self, handle: str, source: str) -> ToolResult:
        return self._execute("GITHUB_GET_A_USER", {"username": handle})

    def verify_claim(self, text: str) -> ToolResult:
        return self._execute("COMPOSIO_SEARCH_SEARCH", {"query": text})

    def send_email(self, to: str, subject: str, body: str) -> ToolResult:
        return self._execute("GMAIL_SEND_EMAIL", {"recipient_email": to, "subject": subject, "body": body})


def get_tools():
    key = os.environ.get("COMPOSIO_API_KEY")
    if key:
        try:
            return ComposioTools(key, os.environ.get("ECHO_COMPOSIO_USER", "echo-fund"))
        except Exception:
            pass  # SDK missing or session failed -> fall back to mock, stay functional
    return MockTools()


def composio_enabled() -> bool:
    return bool(os.environ.get("COMPOSIO_API_KEY"))
