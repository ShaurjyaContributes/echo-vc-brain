"""Cycle-Time Board (spec §7) — the most falsifiable claim in the product, instrumented.

Pure percentile math over first-signal-to-decision durations, plus a projection that
reads `decision.reached` events from the log. p50/p90 + % within the 24h SLA.
"""

import math

from echo.core.events import EventStore

SLA_HOURS = 24.0


def percentile(sorted_values: list[float], p: float) -> float:
    """Nearest-rank percentile on an already-sorted list (p in 0..100).

    Uses ceil, not round: round() is half-to-even (banker's rounding) and would understate
    p50/p90 at half-integer ranks — and this is the product's headline SLA number.
    """
    if not sorted_values:
        raise ValueError("percentile of empty list")
    k = max(1, min(len(sorted_values), math.ceil(p / 100.0 * len(sorted_values))))
    return sorted_values[k - 1]


def cycle_time_metrics(durations_hours: list[float], sla_hours: float = SLA_HOURS) -> dict:
    if not durations_hours:
        return {"p50_hours": None, "p90_hours": None, "pct_within_sla": None, "count": 0}
    s = sorted(durations_hours)
    within = sum(1 for d in s if d <= sla_hours)
    return {
        "p50_hours": percentile(s, 50),
        "p90_hours": percentile(s, 90),
        "pct_within_sla": within / len(s),
        "count": len(s),
    }


def cycle_time_board(store: EventStore, sla_hours: float = SLA_HOURS) -> dict:
    rows = [
        (e.payload.get("company") or "—", e.payload["duration_ms"] / 3_600_000.0)
        for e in store.all_events()
        if e.event_type == "decision.reached"
    ]
    board = cycle_time_metrics([h for _, h in rows], sla_hours)
    board["recent"] = [
        {"company": c, "hours": round(h, 1), "within_sla": h <= sla_hours}
        for c, h in sorted(rows, key=lambda x: x[1])
    ]
    return board
