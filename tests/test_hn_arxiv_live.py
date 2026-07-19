"""Pure parsers for the Hacker News and arXiv live sources (no network in tests)."""

from echo.watchers.arxiv_live import feed_to_signals
from echo.watchers.hn_live import hits_to_signals

HN_HITS = [
    {"objectID": "111", "author": "jane", "title": "Show HN: my tool", "url": "https://x.com", "points": 40, "created_at_i": 1714521600},
    {"objectID": "112", "author": "lowpts", "title": "Show HN: meh", "points": 1, "created_at_i": 1714521600},  # below min points
    {"objectID": "113", "author": "jane", "title": "dup author", "points": 99, "created_at_i": 1714521600},  # deduped
]

ARXIV_FEED = """<?xml version="1.0"?>
<feed xmlns="http://www.w3.org/2005/Atom">
  <entry>
    <id>http://arxiv.org/abs/2405.00001</id>
    <title>Efficient LLM Inference</title>
    <published>2024-05-01T00:00:00Z</published>
    <author><name>Ada Lovelace</name></author>
    <author><name>Second Author</name></author>
  </entry>
</feed>"""


def test_hn_filters_points_and_dedups_authors():
    signals, prov = hits_to_signals(HN_HITS)
    assert [s.actor_handle for s in signals] == ["jane"]
    assert signals[0].signal_type == "launch" and signals[0].tier.value == "T2"
    assert prov["jane"]["source"] == "hackernews"
    assert prov["jane"]["profile_url"] == "https://news.ycombinator.com/user?id=jane"


def test_arxiv_first_author_and_provenance():
    signals, prov = feed_to_signals(ARXIV_FEED)
    assert len(signals) == 1
    assert signals[0].actor_handle == "Ada Lovelace"  # first author only
    assert signals[0].signal_type == "paper_first_author"
    assert prov["Ada Lovelace"]["item_name"] == "Efficient LLM Inference"


def test_arxiv_bad_xml_degrades_to_empty():
    assert feed_to_signals("<not-xml") == ([], {})
