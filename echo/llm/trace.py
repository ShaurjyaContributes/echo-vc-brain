"""Reasoning trace (impl.md §Traceability, stretch goal 1). Non-invasive: agents don't
change — `run_task` records a `TraceStep` whenever a run is active (a contextvar), so
"show me why" is a join, not a feature. `GET /api/runs/{id}/trace` returns the tree.
"""

import contextlib
import contextvars
import hashlib

from echo.core.models import TraceStep

_CURRENT = contextvars.ContextVar("echo_run", default=None)
_RUNS: dict[str, list[TraceStep]] = {}


@contextlib.contextmanager
def traced_run(run_id: str):
    steps: list[TraceStep] = []
    _RUNS[run_id] = steps
    token = _CURRENT.set(steps)
    try:
        yield steps
    finally:
        _CURRENT.reset(token)


def record_step(*, task_id: str, model: str, prompt_version: str, prompt: str, conclusion: str) -> None:
    steps = _CURRENT.get()
    if steps is None:
        return  # not in a traced run — no-op
    steps.append(
        TraceStep(
            step_no=len(steps) + 1,
            task_id=task_id,
            model=model,
            prompt_version=prompt_version,
            input_hash=hashlib.sha256(prompt.encode()).hexdigest()[:16],
            conclusion=conclusion,
        )
    )


def get_trace(run_id: str) -> list[TraceStep] | None:
    return _RUNS.get(run_id)
