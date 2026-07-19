"""GitHub live-discovery parsing (pure, no network): real users only, real provenance."""

from echo.watchers.github_live import repos_to_signals

# Real GitHub repo-search response shape (fixture, not fabricated app data).
ITEMS = [
    {"id": 1, "full_name": "jane/agent", "html_url": "https://github.com/jane/agent",
     "created_at": "2024-05-01T00:00:00Z", "stargazers_count": 900,
     "owner": {"login": "jane", "type": "User", "html_url": "https://github.com/jane"}},
    {"id": 2, "full_name": "bigco/framework", "html_url": "https://github.com/bigco/framework",
     "created_at": "2023-01-01T00:00:00Z", "stargazers_count": 5000,
     "owner": {"login": "bigco", "type": "Organization", "html_url": "https://github.com/bigco"}},
    {"id": 3, "full_name": "jane/second", "html_url": "https://github.com/jane/second",
     "created_at": "2024-06-01T00:00:00Z", "stargazers_count": 100,
     "owner": {"login": "jane", "type": "User", "html_url": "https://github.com/jane"}},
]


def test_orgs_filtered_and_users_deduped():
    signals, provenance = repos_to_signals(ITEMS)
    handles = [s.actor_handle for s in signals]
    assert handles == ["jane"]  # org excluded, jane deduped to first repo
    assert signals[0].tier.value == "T2"
    assert signals[0].signal_type == "repo_release_cadence"


def test_provenance_carries_real_urls():
    _, provenance = repos_to_signals(ITEMS)
    assert provenance["jane"]["source"] == "github"
    assert provenance["jane"]["profile_url"] == "https://github.com/jane"
    assert provenance["jane"]["item_url"] == "https://github.com/jane/agent"
    assert "bigco" not in provenance


def test_real_name_used_when_provided():
    signals, _ = repos_to_signals(ITEMS, {"jane": "Jane McReal"})
    assert signals[0].actor_name == "Jane McReal"  # exact founder name
    assert signals[0].actor_handle == "jane"  # handle stays the login (identity key)


def test_missing_fields_are_skipped_not_invented():
    signals, _ = repos_to_signals([{"owner": {"login": "x", "type": "User"}}])  # no id
    assert signals == []
