"""The credential-blindness firewall (impl.md §Feature allowlist).

Every weighted feature is artefact- or cohort-observable. Credential proxies are
listed in FORBIDDEN and asserted absent at import time — you cannot add
`university_name` as a feature without tripping the import guard and the test that
asserts its absence. `university_region`/`_rank` are context/sourcing only, never here.
"""

from echo.core.enums import Component
from echo.core.errors import FeatureNotAllowlisted

# signal_type -> base weight. All observable; none derive from an institution's name.
BASE_WEIGHT: dict[str, float] = {
    "deployed_product": 1.0,
    "product_active_users": 1.0,
    "repo_release_cadence": 0.6,
    "launch": 0.6,
    "credible_star": 0.4,
    "paper_first_author": 0.9,
    "patent": 0.8,
    "technical_writing": 0.5,
    "team_formation": 0.7,
    "credible_follower": 0.4,
    "selective_program_membership": 0.7,  # innovation-lab / entrepreneur-program cohort
}

COMPONENT_OF: dict[str, Component] = {
    "deployed_product": Component.shipping,
    "product_active_users": Component.shipping,
    "repo_release_cadence": Component.shipping,
    "launch": Component.shipping,
    "paper_first_author": Component.depth,
    "patent": Component.depth,
    "technical_writing": Component.depth,
    "team_formation": Component.pull,
    "credible_follower": Component.pull,
    "credible_star": Component.pull,
    "selective_program_membership": Component.pull,
}

# Credential proxies — may appear as memo context / sourcing metadata, never as a score feature.
FORBIDDEN: frozenset[str] = frozenset(
    {
        "university_name",
        "university_rank",
        "university_region",
        "school_name",
        "employer_brand",
        "internship_employer_brand",
        "investor_name",
    }
)

# Import-time guards: credential-blindness and completeness.
assert not (set(BASE_WEIGHT) & FORBIDDEN), "credential proxy leaked into scoring allowlist"
assert set(BASE_WEIGHT) == set(COMPONENT_OF), "every allowlisted feature needs a component"


def base_weight(signal_type: str) -> float:
    try:
        return BASE_WEIGHT[signal_type]
    except KeyError:
        raise FeatureNotAllowlisted(signal_type)


def component_of(signal_type: str) -> Component:
    try:
        return COMPONENT_OF[signal_type]
    except KeyError:
        raise FeatureNotAllowlisted(signal_type)
