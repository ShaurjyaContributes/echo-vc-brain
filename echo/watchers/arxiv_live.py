"""Live founder discovery from arXiv (public API — real first-author preprints, no key).

Parsed from the Atom feed with stdlib xml.etree. Network/parse errors degrade to empty.
"""

import xml.etree.ElementTree as ET

import httpx

from echo.core.enums import Tier
from echo.watchers.base import RawSignal
from echo.watchers.util import parse_dt

ARXIV_API = "https://export.arxiv.org/api/query"
_ATOM = "{http://www.w3.org/2005/Atom}"


def feed_to_signals(xml_text: str) -> tuple[list[RawSignal], dict]:
    """Pure: arXiv Atom feed -> first-author paper signals + provenance."""
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError:
        return [], {}

    signals: list[RawSignal] = []
    provenance: dict[str, dict] = {}
    seen: set[str] = set()
    for entry in root.findall(f"{_ATOM}entry"):
        authors = entry.findall(f"{_ATOM}author/{_ATOM}name")
        if not authors or not authors[0].text:
            continue
        first = authors[0].text.strip()
        if not first or first in seen:
            continue
        seen.add(first)
        paper_id = (entry.findtext(f"{_ATOM}id") or "").strip()
        title = " ".join((entry.findtext(f"{_ATOM}title") or "").split())
        published = (entry.findtext(f"{_ATOM}published") or "").strip()
        signals.append(
            RawSignal(
                watcher_id="arxiv", external_id=f"arxiv:{paper_id}", kind="paper.published",
                actor_handle=first, actor_name=first, signal_type="paper_first_author", tier=Tier.T2,
                independence_group=paper_id or first, occurred_at=parse_dt(published),
            )
        )
        provenance[first] = {"source": "arxiv", "profile_url": paper_id, "item_url": paper_id, "item_name": title}
    return signals, provenance


def discover(query: str, limit: int = 8, client: httpx.Client | None = None):
    try:
        owns = client or httpx.Client(timeout=15, follow_redirects=True)
        try:
            r = owns.get(ARXIV_API, params={"search_query": f"all:{query}", "start": 0, "max_results": limit})
            r.raise_for_status()
            text = r.text
        finally:
            if client is None:
                owns.close()
    except Exception:
        return [], {}
    return feed_to_signals(text)
