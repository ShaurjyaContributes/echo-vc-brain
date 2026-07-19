"""GitHubWatcher. Raw star count is NOT a signal (anti-gaming); only credible stars,
release cadence, and shipped releases become evidence."""

from datetime import datetime

from echo.core.enums import Tier
from echo.watchers.base import RawSignal

VELOCITY_MIN_COMMITS_PER_DAY = 1.0


class GitHubWatcher:
    WATCHER_ID = "github"
    PRECISION_PRIOR = 0.35
    COST_UNITS = 2

    def external_id(self, item: dict) -> str:
        return f"gh:{item['id']}"

    def to_signals(self, item: dict) -> list[RawSignal]:
        rid = item["id"]  # stable id — the repo URL can change (rename), the id cannot
        handle = item["owner"]
        name = item.get("owner_name")
        geo = item.get("geo")
        url = item["html_url"]
        occurred = datetime.fromisoformat(item["created_at"])
        out: list[RawSignal] = []

        if item.get("has_release"):
            out.append(self._sig(rid, "release", "release.published", "deployed_product", Tier.T1, url, handle, name, geo, occurred))
        if item.get("commits_per_day", 0.0) >= VELOCITY_MIN_COMMITS_PER_DAY:
            out.append(self._sig(rid, "velocity", "repo.velocity", "repo_release_cadence", Tier.T2, url, handle, name, geo, occurred))
        # credible stars only — starring accounts that passed their own shipping check
        for star in item.get("credible_stars", []):
            out.append(self._sig(rid, f"star:{star}", "repo.credible_star", "credible_star", Tier.T2, f"star:{star}", handle, name, geo, occurred))
        # item["stars"] (raw count) is deliberately ignored.
        return out

    def _sig(self, rid, disc, kind, signal_type, tier, group, handle, name, geo, occurred) -> RawSignal:
        return RawSignal(
            watcher_id=self.WATCHER_ID, external_id=f"gh:{rid}:{disc}", kind=kind,
            actor_handle=handle, actor_name=name, geo=geo,
            signal_type=signal_type, tier=tier, independence_group=group, occurred_at=occurred,
        )
