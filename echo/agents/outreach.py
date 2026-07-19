"""A13 OutreachWriter (impl.md §Agent catalogue). Sonnet: person + the specific artefact
that impressed us -> a short, specific outreach message. Must cite the artefact; no generic
flattery (spec: outreach that can't cite the artefact it reacts to is spam)."""

from pydantic import BaseModel, Field

from echo.llm.client import LLMClient
from echo.llm.task import LLMTask, run_task


class OutreachDraft(BaseModel):
    subject: str = Field(min_length=1, max_length=140)
    body: str = Field(min_length=1, max_length=1200)
    cited_evidence: str = Field(min_length=1)  # the exact artefact referenced


OUTREACH_WRITER = LLMTask(
    task_id="outreach.write",
    model="sonnet",
    prompt_version="v1",
    system=(
        "Write a short, specific, respectful cold outreach from a VC that writes $100K checks "
        "in 24 hours. You MUST cite the exact artefact that impressed us (their repo / paper / "
        "launch) in `cited_evidence` and reference it concretely in the body. No generic "
        "flattery, no buzzwords. Under 90 words. Sound like a sharp human, not a template."
    ),
    output_model=OutreachDraft,
    max_tokens=600,
)


def draft_outreach(name: str, artefact: str, client: LLMClient) -> OutreachDraft:
    result = run_task(OUTREACH_WRITER, client, f"Founder: {name}\nArtefact to cite: {artefact}")
    assert isinstance(result, OutreachDraft)
    return result
