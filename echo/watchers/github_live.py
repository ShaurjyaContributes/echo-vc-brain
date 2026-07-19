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


def repos_to_signals(items: list[dict], names: dict[str, str] | None = None) -> tuple[list[RawSignal], dict]:
    """Pure: turn GitHub repo-search items into signals + provenance. Users only, deduped.
    `names` maps login -> the user's real name (from the GitHub user API); falls back to login."""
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
        real_name = (names or {}).get(login) or login  # exact founder name when known, else the login
        # a real, public, individually-owned repo is a third-party-observable shipped artefact
        signals.append(
            RawSignal(
                watcher_id="github",
                external_id=f"gh:{repo['id']}:live",
                kind="repo.public",
                actor_handle=login,
                actor_name=real_name,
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


_NAME_CACHE: dict[str, str] = {}  # login -> real name, so repeated searches don't re-fetch


def _headers(token: str | None) -> dict:
    headers = {"Accept": "application/vnd.github+json"}
    tok = token or os.environ.get("GITHUB_TOKEN")
    if tok:
        headers["Authorization"] = f"Bearer {tok}"
    return headers


def _kept_logins(items: list[dict], limit: int) -> list[str]:
    logins: list[str] = []
    for repo in items:
        owner = repo.get("owner") or {}
        login = owner.get("login")
        if owner.get("type") == "User" and login and repo.get("id") and login not in logins:
            logins.append(login)
        if len(logins) >= limit:
            break
    return logins


def _fetch_name(login: str, client: httpx.Client, headers: dict) -> str:
    if login in _NAME_CACHE:
        return _NAME_CACHE[login]
    name = login
    try:
        r = client.get(f"{GITHUB_API}/users/{login}", headers=headers)
        if r.status_code == 200:
            name = r.json().get("name") or login  # the exact founder name; fall back to login
    except Exception:
        pass
    _NAME_CACHE[login] = name
    return name


def discover(query: str, limit: int = 8, token: str | None = None, client: httpx.Client | None = None):
    """Search GitHub for real founders matching the query, resolving each owner's real name.
    Returns (signals, provenance)."""
    try:
        owns = client or httpx.Client(timeout=12)
        try:
            headers = _headers(token)
            params = {"q": query.strip() or "stars:>1000", "sort": "stars", "order": "desc",
                      "per_page": min(max(limit * 3, 10), 50)}
            r = owns.get(f"{GITHUB_API}/search/repositories", params=params, headers=headers)
            r.raise_for_status()
            items = r.json().get("items", [])
            names = {lg: _fetch_name(lg, owns, headers) for lg in _kept_logins(items, limit)}
        finally:
            if client is None:
                owns.close()
    except Exception:
        return [], {}
    signals, provenance = repos_to_signals(items, names)
    return signals[:limit], {k: provenance[k] for k in list(provenance)[:limit]}
