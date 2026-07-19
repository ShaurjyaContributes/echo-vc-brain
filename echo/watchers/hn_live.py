"""Live founder discovery from Hacker News (Algolia API — real Show HN launches, no key).

Each result is a real HN user with a real launch post. Network errors degrade to empty.
"""

import httpx

from echo.core.enums import Tier
from echo.watchers.base import RawSignal
from echo.watchers.util import parse_epoch

HN_API = "https://hn.algolia.com/api/v1/search"
MIN_POINTS = 3


def hits_to_signals(hits: list[dict]) -> tuple[list[RawSignal], dict]:
    """Pure: Algolia hits -> launch signals + provenance. Deduped by author."""
    signals: list[RawSignal] = []
    provenance: dict[str, dict] = {}
    seen: set[str] = set()
    for h in hits:
        author = h.get("author")
        oid = h.get("objectID")
        if not author or not oid or author in seen:
            continue
        if (h.get("points") or 0) < MIN_POINTS:
            continue
        seen.add(author)
        story = h.get("url") or f"https://news.ycombinator.com/item?id={oid}"
        signals.append(
            RawSignal(
                watcher_id="hackernews", external_id=f"hn:{oid}", kind="launch.posted",
                actor_handle=author, actor_name=author, signal_type="launch", tier=Tier.T2,
                independence_group=f"hn:{oid}", occurred_at=parse_epoch(h.get("created_at_i")),
            )
        )
        provenance[author] = {
            "source": "hackernews",
            "profile_url": f"https://news.ycombinator.com/user?id={author}",
            "item_url": story,
            "item_name": h.get("title"),
            "points": h.get("points", 0),
        }
    return signals, provenance


def discover(query: str, limit: int = 8, client: httpx.Client | None = None):
    try:
        owns = client or httpx.Client(timeout=12)
        try:
            r = owns.get(HN_API, params={"query": query, "tags": "show_hn", "hitsPerPage": limit * 2})
            r.raise_for_status()
            hits = r.json().get("hits", [])
        finally:
            if client is None:
                owns.close()
    except Exception:
        return [], {}
    signals, provenance = hits_to_signals(hits)
    return signals[:limit], {k: provenance[k] for k in list(provenance)[:limit]}
