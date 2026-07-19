"""A10 MemoComposer + A11 AdversaryAgent (impl.md §Agent catalogue).

Memo: every section must carry evidence_refs; the padding_guard drops sections with none
(length is not a proxy for rigour). Gaps are printed, never filled.
Adversary: the strongest bear case — 3 falsifying conditions + what would settle each.
"""

from echo.core.models import BearCase, MemoDoc, MemoSection
from echo.llm.client import LLMClient
from echo.llm.grounding import drop_ungrounded
from echo.llm.task import LLMTask, run_task

MEMO_COMPOSER = LLMTask(
    task_id="memo.compose",
    model="sonnet",
    prompt_version="v1",
    system=(
        "Compose an investment memo from the claims and axis assessments. Sections: "
        "Company snapshot, Investment hypotheses, SWOT, Problem & product, Traction & KPIs. "
        "Every section body must cite the evidence it rests on via evidence_refs. Emit an "
        "optional section ONLY if evidence exists — never pad. List unknowns in `gaps` "
        "(e.g. 'Cap table: not disclosed'); never fabricate a missing number."
    ),
    output_model=MemoDoc,
    max_tokens=3072,
)

ADVERSARY = LLMTask(
    task_id="memo.adversary",
    model="sonnet",
    prompt_version="v1",
    system=(
        "Write the strongest bear case as up to 3 falsifying conditions: for each, state "
        "what would have to be true for this investment to fail, and the specific evidence "
        "that would settle it."
    ),
    output_model=BearCase,
    max_tokens=1024,
)


def compose_memo(dossier: str, client: LLMClient, guard: bool = True) -> MemoDoc:
    memo = run_task(MEMO_COMPOSER, client, dossier)
    assert isinstance(memo, MemoDoc)
    # padding_guard: a section with no evidence is filler — drop it. Founder-footprint memos
    # (no deck) are grounded in the dossier itself, so they pass guard=False to keep sections.
    sections: list[MemoSection] = [s for s in memo.sections if s.evidence_refs] if guard else list(memo.sections)
    return MemoDoc(sections=sections, gaps=memo.gaps)


def adversary(memo_text: str, client: LLMClient) -> BearCase:
    result = run_task(ADVERSARY, client, memo_text)
    assert isinstance(result, BearCase)
    return result


__all__ = ["compose_memo", "adversary", "drop_ungrounded"]
