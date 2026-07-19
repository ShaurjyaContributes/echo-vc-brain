"""A1 DeckExtractor (impl.md §Agent catalogue). Haiku: deck text -> atomic claims.

One claim per assertion; compound sentences are split. Every claim is grounded by a
`locator` (slide + text span) — grounding-by-construction, since the schema requires it.
The agent extracts and locates; it never scores and never infers facts not in the deck.
"""

from pydantic import BaseModel, Field

from echo.core.enums import AssertedBy, ClaimType
from echo.llm.client import LLMClient
from echo.llm.task import LLMTask, run_task


class DeckLocator(BaseModel):
    slide_no: int = Field(ge=1)
    text_span: str = Field(min_length=1)


class ExtractedClaim(BaseModel):
    text: str = Field(min_length=3, max_length=400)
    claim_type: ClaimType
    falsifiable: bool
    locator: DeckLocator
    asserted_by: AssertedBy = AssertedBy.founder_deck


class DeckExtraction(BaseModel):
    claims: list[ExtractedClaim]


DECK_EXTRACTOR = LLMTask(
    task_id="deck.extract_claims",
    model="haiku",
    prompt_version="v1",
    system=(
        "You extract atomic, falsifiable claims from a startup pitch deck. "
        "One claim per assertion — split compound sentences into separate claims. "
        "For every claim, cite the slide number and the exact text span it came from. "
        "Mark `falsifiable=false` for unscoreable puffery like 'best-in-class UX'. "
        "Do not infer, summarize, or add any fact that is not written in the deck."
    ),
    output_model=DeckExtraction,
    max_tokens=2048,
)


def extract_claims(deck_text: str, client: LLMClient) -> list[ExtractedClaim]:
    result = run_task(DECK_EXTRACTOR, client, deck_text)
    assert isinstance(result, DeckExtraction)
    return result.claims
