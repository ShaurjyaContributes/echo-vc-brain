"""DeckExtractor: deck text -> grounded atomic claims (via a fake client)."""

from echo.agents.deck_extractor import extract_claims
from echo.llm.client import FakeClient

DECK_RESPONSE = {
    "claims": [
        {
            "text": "We have 40 paying customers",
            "claim_type": "traction",
            "falsifiable": True,
            "locator": {"slide_no": 4, "text_span": "40 paying customers"},
        },
        {
            "text": "Best-in-class UX",
            "claim_type": "other",
            "falsifiable": False,
            "locator": {"slide_no": 2, "text_span": "best-in-class UX"},
        },
    ]
}


def test_extract_claims_parses_and_grounds():
    claims = extract_claims("...deck...", FakeClient([DECK_RESPONSE]))
    assert len(claims) == 2
    # every claim is grounded by construction (locator required)
    assert all(c.locator.slide_no >= 1 for c in claims)
    # puffery is flagged unfalsifiable
    assert [c.falsifiable for c in claims] == [True, False]
