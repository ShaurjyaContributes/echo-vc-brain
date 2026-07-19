"""LLMTask runner invariants (impl.md §Acceptance › AI): structured output mandatory,
one validation-retry then clean failure, never coerced."""

import pytest

from echo.agents.deck_extractor import DeckExtraction
from echo.llm.client import FakeClient
from echo.llm.errors import AgentOutputError
from echo.llm.grounding import drop_ungrounded

VALID = {
    "claims": [
        {
            "text": "ARR is $40k MRR",
            "claim_type": "revenue",
            "falsifiable": True,
            "locator": {"slide_no": 4, "text_span": "$40k MRR"},
        }
    ]
}
INVALID = {"claims": [{"text": "x", "claim_type": "revenue"}]}  # text<3, missing fields


def _run(responses):
    from echo.agents.deck_extractor import DECK_EXTRACTOR
    from echo.llm.task import run_task

    client = FakeClient(responses)
    return run_task(DECK_EXTRACTOR, client, "deck text"), client


def test_tool_schema_from_pydantic():
    from echo.llm.task import pydantic_tool_schema

    schema = pydantic_tool_schema(DeckExtraction)
    assert "claims" in schema["properties"]


def test_valid_output_returned():
    out, client = _run([VALID])
    assert isinstance(out, DeckExtraction)
    assert out.claims[0].text == "ARR is $40k MRR"
    assert len(client.calls) == 1


def test_retry_once_then_succeed():
    out, client = _run([INVALID, VALID])
    assert isinstance(out, DeckExtraction)
    assert len(client.calls) == 2  # first failed validation, second succeeded


def test_exhausted_retries_fail_cleanly():
    with pytest.raises(AgentOutputError) as exc:
        _run([INVALID, INVALID])
    assert exc.value.code == "SCHEMA_INVALID"


def test_grounding_drops_ungrounded_items():
    from pydantic import BaseModel

    class Item(BaseModel):
        evidence_refs: list[str] = []

    kept, dropped = drop_ungrounded([Item(evidence_refs=["e1"]), Item()])
    assert len(kept) == 1 and dropped == 1
