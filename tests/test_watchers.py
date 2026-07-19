"""Watchers: pure to_signals over fixtures, stable idempotency keys, anti-gaming."""

from echo.watchers import ArxivWatcher, CohortWatcher, GitHubWatcher, HackerNewsWatcher

REPO = {
    "id": 999,
    "owner": "jdoe",
    "owner_name": "Jane Doe",
    "geo": "DACH",
    "html_url": "https://github.com/jdoe/thing",
    "created_at": "2026-03-01T00:00:00+00:00",
    "has_release": True,
    "commits_per_day": 3.0,
    "credible_stars": ["famous_builder"],
    "stars": 50000,  # raw count — must be ignored
}


def test_github_signals_and_anti_gaming():
    sigs = GitHubWatcher().to_signals(REPO)
    kinds = {s.kind for s in sigs}
    assert kinds == {"release.published", "repo.velocity", "repo.credible_star"}
    types = {s.signal_type for s in sigs}
    # raw star count never becomes a signal; only credible_star does
    assert "credible_star" in types
    assert all(s.signal_type != "star_count" for s in sigs)


def test_github_external_id_stable():
    assert GitHubWatcher().external_id(REPO) == "gh:999"
    assert GitHubWatcher().external_id(REPO) == GitHubWatcher().external_id(dict(REPO))


def test_github_signal_keys_stable_across_repo_rename():
    # B4 regression: idempotency keys are built from the repo id, not the mutable URL.
    renamed = {**REPO, "html_url": "https://github.com/jdoe/renamed"}
    ids1 = sorted(s.external_id for s in GitHubWatcher().to_signals(REPO))
    ids2 = sorted(s.external_id for s in GitHubWatcher().to_signals(renamed))
    assert ids1 == ids2


def test_hackernews_requires_show_hn_and_points():
    hn = HackerNewsWatcher()
    base = {"id": 1, "author": "jdoe", "created_at": "2026-03-01T00:00:00+00:00"}
    assert hn.to_signals({**base, "show_hn": True, "points": 12})[0].signal_type == "launch"
    assert hn.to_signals({**base, "show_hn": True, "points": 2}) == []
    assert hn.to_signals({**base, "show_hn": False, "points": 99}) == []


def test_arxiv_first_author_only():
    ax = ArxivWatcher()
    item = {"arxiv_id": "2601.1", "author_handle": "jdoe", "published_at": "2026-02-01T00:00:00+00:00"}
    assert ax.to_signals({**item, "is_first_author": True})[0].signal_type == "paper_first_author"
    assert ax.to_signals({**item, "is_first_author": False}) == []


def test_cohort_emits_channel_for_sourcing_graph():
    sigs = CohortWatcher().to_signals(
        {"program": "MIT delta v", "member_handle": "jdoe", "joined_at": "2026-01-05T00:00:00+00:00"}
    )
    assert sigs[0].signal_type == "selective_program_membership"
    assert sigs[0].channel == "MIT delta v"
