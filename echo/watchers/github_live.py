"""Live founder discovery from the public GitHub API — REAL people, REAL repos.

Every result carries its real profile + repo URL (the proof it isn't fabricated). Only
individual users are kept (orgs filtered out). Optional GITHUB_TOKEN raises the rate limit;
unauthenticated works for light use. Network errors degrade to an empty result, never
invented data.
"""

import os

import httpx

from echo.core.enums import Tier
from echo.watchers.base import RawSignal
from echo.watchers.util import parse_dt as _parse_dt

GITHUB_API = "https://api.github.com"


def repos_to_signals(items: list[dict]) -> tuple[list[RawSignal], dict]:
    """Pure: turn GitHub repo-search items into signals + provenance. Users only, deduped."""
    signals: list[RawSignal] = []
    provenance: dict[str, dict] = {}
    seen: set[str] = set()
    for repo in items:
        owner = repo.get("owner") or {}
        login = owner.get("login")
        # founders are people, not orgs
        if not login or owner.get("type") != "User" or login in seen:
            continue
        if not repo.get("id"):
            continue
        seen.add(login)
        url = repo.get("html_url") or f"https://github.com/{login}"
        # a real, public, individually-owned repo is a third-party-observable shipped artefact
        signals.append(
            RawSignal(
                watcher_id="github",
                external_id=f"gh:{repo['id']}:live",
                kind="repo.public",
                actor_handle=login,
                actor_name=login,
                signal_type="repo_release_cadence",
                tier=Tier.T2,
                independence_group=url,
                occurred_at=_parse_dt(repo.get("created_at")),
            )
        )
        provenance[login] = {
            "source": "github",
            "profile_url": owner.get("html_url") or f"https://github.com/{login}",
            "item_url": url,
            "item_name": repo.get("full_name"),
            "stars": repo.get("stargazers_count", 0),
        }
    return signals, provenance


def _search_repos(query: str, limit: int, token: str | None, client: httpx.Client | None) -> list[dict]:
    headers = {"Accept": "application/vnd.github+json"}
    tok = token or os.environ.get("GITHUB_TOKEN")
    if tok:
        headers["Authorization"] = f"Bearer {tok}"
    params = {"q": query.strip() or "stars:>1000", "sort": "stars", "order": "desc",
              "per_page": min(max(limit * 3, 10), 50)}
    owns = client or httpx.Client(timeout=12)
    try:
        r = owns.get(f"{GITHUB_API}/search/repositories", params=params, headers=headers)
        r.raise_for_status()
        return r.json().get("items", [])
    finally:
        if client is None:
            owns.close()


def discover(query: str, limit: int = 8, token: str | None = None, client: httpx.Client | None = None):
    """Search GitHub for real founders matching the query. Returns (signals, provenance)."""
    try:
        items = _search_repos(query, limit, token, client)
    except Exception:
        return [], {}
    signals, provenance = repos_to_signals(items)
    return signals[:limit], {k: provenance[k] for k in list(provenance)[:limit]}
