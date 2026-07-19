from echo.watchers.arxiv import ArxivWatcher
from echo.watchers.base import RawSignal, Watcher
from echo.watchers.cohorts import CohortWatcher
from echo.watchers.github import GitHubWatcher
from echo.watchers.hackernews import HackerNewsWatcher

__all__ = [
    "RawSignal",
    "Watcher",
    "GitHubWatcher",
    "HackerNewsWatcher",
    "ArxivWatcher",
    "CohortWatcher",
]
