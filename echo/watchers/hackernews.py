"""HackerNewsWatcher. Show HN launches with real points become 'launch' evidence.
Comment-quality judgement is deferred to an agent (stored as a claim), never a raw score."""

from datetime import datetime

from echo.core.enums import Tier
from echo.watchers.base import RawSignal

MIN_POINTS = 5


class HackerNewsWatcher:
    WATCHER_ID = "hackernews"
    PRECISION_PRIOR = 0.30
    COST_UNITS = 1

    def external_id(self, item: dict) -> str:
        return f"hn:{item['id']}"

    def to_signals(self, item: dict) -> list[RawSignal]:
        if not item.get("show_hn"):
            return []
        if item.get("points", 0) < MIN_POINTS:
            return []
        return [
            RawSignal(
                watcher_id=self.WATCHER_ID,
                external_id=self.external_id(item),
                kind="launch.posted",
                actor_handle=item["author"],
                actor_name=item.get("author_name"),
                geo=item.get("geo"),
                signal_type="launch",
                tier=Tier.T2,
                independence_group=f"hn:{item['id']}",
                occurred_at=datetime.fromisoformat(item["created_at"]),
            )
        ]
