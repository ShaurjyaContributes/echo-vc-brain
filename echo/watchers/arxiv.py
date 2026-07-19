"""ArxivWatcher. First-author preprints in thesis sectors become 'paper_first_author'
depth evidence."""

from datetime import datetime

from echo.core.enums import Tier
from echo.watchers.base import RawSignal


class ArxivWatcher:
    WATCHER_ID = "arxiv"
    PRECISION_PRIOR = 0.45
    COST_UNITS = 1

    def external_id(self, item: dict) -> str:
        return f"arxiv:{item['arxiv_id']}"

    def to_signals(self, item: dict) -> list[RawSignal]:
        if not item.get("is_first_author", False):
            return []
        return [
            RawSignal(
                watcher_id=self.WATCHER_ID,
                external_id=self.external_id(item),
                kind="paper.published",
                actor_handle=item["author_handle"],
                actor_name=item.get("author_name"),
                geo=item.get("geo"),
                signal_type="paper_first_author",
                tier=Tier.T2,
                independence_group=f"arxiv:{item['arxiv_id']}",
                occurred_at=datetime.fromisoformat(item["published_at"]),
            )
        ]
