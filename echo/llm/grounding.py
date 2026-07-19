"""Grounding gate (impl.md §Grounding gate): drop any output item with no evidence.

Shared helper so every agent enforces "no claim without a source" the same way and
reports how many items it dropped (the memo's grounding rate is 1 - dropped/total).
"""

from typing import TypeVar

from pydantic import BaseModel

T = TypeVar("T", bound=BaseModel)


def drop_ungrounded(items: list[T], key: str = "evidence_refs") -> tuple[list[T], int]:
    kept = [i for i in items if getattr(i, key, None)]
    return kept, len(items) - len(kept)
