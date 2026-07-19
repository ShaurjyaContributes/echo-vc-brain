"""Channel Yield Model (C6) — learns P(quality | channel) from OUTCOMES, not volume.

A channel producing many candidates but zero funded deals gets its budget cut. Yield
feeds the crawl scheduler and the UI suggestion engine. Pure over event counts.
"""

from collections import defaultdict

from echo.core.events import EventStore

EXPLORE_FLOOR = 0.10  # cold channels keep a floor of budget so the model can't collapse early


def yield_from_counts(candidates: int, funded: int) -> float:
    return funded / candidates if candidates else 0.0


def channel_yield_board(store: EventStore) -> list[dict]:
    candidates: dict[str, int] = defaultdict(int)
    funded: dict[str, int] = defaultdict(int)
    for e in store.all_events():
        if e.event_type == "person.channel_added":
            candidates[e.payload["channel"]] += 1
        elif e.event_type == "outcome.funded":
            funded[e.payload["channel"]] += 1

    channels = sorted(set(candidates) | set(funded))
    rows = [
        {
            "channel": c,
            "candidates": candidates[c],
            "funded": funded[c],
            "yield": yield_from_counts(candidates[c], funded[c]),
        }
        for c in channels
    ]

    # Budget ∝ yield, normalized to sum to 1. When every channel is cold (no outcomes yet),
    # explore evenly rather than leaving budget unallocated.
    total_yield = sum(r["yield"] for r in rows)
    n = len(rows) or 1
    for r in rows:
        if total_yield == 0:
            r["suggested_budget"] = 1.0 / n
        else:
            r["suggested_budget"] = EXPLORE_FLOOR / n + (1 - EXPLORE_FLOOR) * (r["yield"] / total_yield)
    rows.sort(key=lambda r: r["yield"], reverse=True)
    return rows
