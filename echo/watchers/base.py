"""Watcher contract (impl.md §Ingestion). `to_signals` is pure, synchronous, and
fixture-testable — no network in tests. Watchers emit typed signals ONLY; they never
write to person/claim/score tables.

Each signal already carries the allowlisted founder `signal_type`, its `tier`, and its
`independence_group`, so ingestion stays generic and the credential-blind allowlist is the
only place feature legitimacy is decided.
"""

from datetime import datetime
from typing import Protocol

from pydantic import BaseModel, Field

from echo.core.enums import Tier


class RawSignal(BaseModel):
    watcher_id: str
    external_id: str  # stable idempotency key across re-crawls
    kind: str
    # The unique per-source identity anchor (e.g. github login) — the watcher must ensure
    # it uniquely identifies one account on that source; it drives deterministic matching.
    actor_handle: str = Field(min_length=1)
    actor_name: str | None = None
    geo: str | None = None
    signal_type: str  # allowlisted founder feature
    tier: Tier
    independence_group: str
    occurred_at: datetime
    channel: str | None = None  # populated by cohort/program watchers -> sourcing graph


class Watcher(Protocol):
    WATCHER_ID: str
    PRECISION_PRIOR: float
    COST_UNITS: int

    def to_signals(self, item: dict) -> list[RawSignal]: ...
    def external_id(self, item: dict) -> str: ...
