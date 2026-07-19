"""Market snapshot for a founder's sector — fabricate-with-a-hook.

No live market-data source is wired yet, so this returns a deterministic, clearly-labelled
simulated snapshot (seeded by sector so it's stable per founder). When MARKET_DATA_API_KEY is
set, swap the body for a real provider call — the shape stays identical, so the memo pipeline
and UI don't change.
"""

import hashlib
import os

_TIMINGS = ["early but accelerating", "favorable — tailwinds building", "crowded, timing-sensitive"]
_COMPETITOR_POOL = ["incumbent suite", "well-funded startup", "open-source alternative", "in-house builds"]


def market_snapshot(sector: str, keywords: str = "") -> dict:
    if os.environ.get("MARKET_DATA_API_KEY"):
        # Hook: call the real provider here; return the same shape with live=True.
        pass
    seed = int(hashlib.sha256((sector or keywords or "technology").encode()).hexdigest(), 16)
    return {
        "live": False,
        "sector": sector,
        "tam_usd_b": 5 + seed % 60,
        "growth_pct": 8 + seed % 24,
        "timing": _TIMINGS[seed % len(_TIMINGS)],
        "competitors": [_COMPETITOR_POOL[(seed >> (i * 3)) % len(_COMPETITOR_POOL)] for i in range(2)],
        "note": "simulated market data — set MARKET_DATA_API_KEY for live figures",
    }
