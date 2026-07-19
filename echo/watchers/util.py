"""Shared datetime parsing for live watchers."""

from datetime import datetime, timezone


def parse_dt(s: str | None) -> datetime:
    if not s:
        return datetime.now(timezone.utc)
    try:
        return datetime.fromisoformat(s.replace("Z", "+00:00"))
    except ValueError:
        return datetime.now(timezone.utc)


def parse_epoch(i) -> datetime:
    try:
        return datetime.fromtimestamp(int(i), tz=timezone.utc)
    except (ValueError, TypeError):
        return datetime.now(timezone.utc)
