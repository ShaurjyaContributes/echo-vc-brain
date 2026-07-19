"""DemoClient — canned, schema-valid LLM responses so the full experience runs with no
API key and no cost. Auto-selected by the API when ANTHROPIC_API_KEY is absent/placeholder.
Keyed by tool_name (task_id with '.'->'_'), so order doesn't matter.
"""

from typing import Any

_E1 = {"evidence_id": "11111111-1111-1111-1111-111111111111", "tier": "T1"}
_E0 = {"evidence_id": "22222222-2222-2222-2222-222222222222", "tier": "T0"}

CANNED: dict[str, dict] = {
    "deck_extract_claims": {
        "claims": [
            {"text": "We have 40 paying customers", "claim_type": "traction", "falsifiable": True,
             "locator": {"slide_no": 4, "text_span": "40 paying customers"}},
            {"text": "12 enterprise logos on our customer slide", "claim_type": "traction", "falsifiable": True,
             "locator": {"slide_no": 9, "text_span": "12 logos"}},
            {"text": "ARR is $40K MRR", "claim_type": "revenue", "falsifiable": True,
             "locator": {"slide_no": 5, "text_span": "$40K MRR"}},
            {"text": "Best-in-class developer experience", "claim_type": "other", "falsifiable": False,
             "locator": {"slide_no": 2, "text_span": "best-in-class"}},
        ]
    },
    "validator_internal_consistency": {
        "contradictions": [
            {"claim_a": 0, "claim_b": 1,
             "rationale": "40 paying customers (slide 4) vs 12 logos (slide 9) — inconsistent counts"}
        ]
    },
    "axis_founder_reason": {
        "drivers": [{"text": "Shipped and deployed the core product to real users", "evidence_refs": []}],
        "risks": [{"text": "Thin public track record; first-time founder", "evidence_refs": []}],
    },
    "axis_market_reason": {
        "rating": "bullish", "tam_assumption_stated": True, "confidence": 0.62,
        "drivers": [{"text": "Large, growing dev-tools TAM", "evidence_refs": []}],
        "risks": [{"text": "Crowded category with funded incumbents", "evidence_refs": []}],
    },
    "axis_idea_reason": {
        "verdict": "survives", "pivot_thesis": None, "confidence": 0.6,
        "drivers": [{"text": "The wedge is concrete and differentiated", "evidence_refs": []}],
        "risks": [{"text": "Distribution is unproven", "evidence_refs": []}],
    },
    "memo_compose": {
        "sections": [
            {"title": "Company snapshot", "body": "Early-stage dev-tools company with a deployed product and initial paying users.",
             "evidence_refs": [_E1]},
            {"title": "Traction & KPIs", "body": "Reports 40 paying customers and $40K MRR; the customer count is internally inconsistent (see gaps).",
             "evidence_refs": [_E0]},
        ],
        "gaps": ["Cap table: not disclosed", "Customer count: 40 (slide 4) vs 12 (slide 9) — unresolved"],
    },
    "memo_adversary": {
        "conditions": [
            {"condition": "The 40-customer figure is inflated and real paying logos are ~12",
             "evidence_that_would_settle": "Signed contracts or a payment-processor export"},
            {"condition": "The category is winner-take-all and a funded incumbent locks distribution",
             "evidence_that_would_settle": "Win/loss data against the incumbent"},
        ]
    },
    "probe_generate": {
        "kind": "build_task",
        "prompt": "In 45 minutes, build a tiny CLI that ingests a CSV of your own users and prints your top-3 activation drop-off points. Link the repo.",
        "expected_artefact": "A public repo link with a runnable CLI",
        "time_box_minutes": 45,
        "rubric": [
            {"criterion": "Runs on the provided sample", "max_points": 10},
            {"criterion": "Correctly identifies the drop-off", "max_points": 10},
            {"criterion": "Code clarity", "max_points": 5},
        ],
        "anti_llm_controls": ["Use your product's real activation funnel",
                              "Reference a specific onboarding decision you made"],
    },
    "probe_grade": {
        "scores": [
            {"criterion": "Runs on the provided sample", "points": 9, "rationale": "Runs cleanly"},
            {"criterion": "Correctly identifies the drop-off", "points": 8, "rationale": "Right points"},
            {"criterion": "Code clarity", "points": 4, "rationale": "Readable"},
        ]
    },
    "query_plan": {"geo": "DACH", "min_founder_score": None, "channels": ["MIT delta v"], "sectors": ["devtools"]},
}


class DemoClient:
    def call_tool(self, *, tool_name: str, **_: Any) -> dict:
        return CANNED.get(tool_name, {})
