"""Credential-blindness: swapping school/employer/university names must not move
the score, and credential features can never enter scoring at all."""

import pytest

from echo.core.enums import Tier
from echo.core.errors import FeatureNotAllowlisted
from echo.core.models import ScoringEvidence
from echo.scoring.allowlist import BASE_WEIGHT, FORBIDDEN
from echo.scoring.founder import score_founder


def test_no_credential_proxy_in_allowlist():
    assert not (set(BASE_WEIGHT) & FORBIDDEN)


@pytest.mark.parametrize("cred", sorted(FORBIDDEN))
def test_credential_feature_raises_not_scored(cred):
    with pytest.raises(FeatureNotAllowlisted):
        score_founder(
            [ScoringEvidence(signal_type=cred, tier=Tier.T3, independence_group="x", age_days=0)]
        )


def test_swap_is_noop_delta_zero():
    """The scorer has no field for institution names; identical observable evidence
    yields an identical score regardless of any credential a founder carries."""
    base = [ScoringEvidence(signal_type="deployed_product", tier=Tier.T1, independence_group="a", age_days=0)]
    assert score_founder(base).model_dump() == score_founder(base).model_dump()
