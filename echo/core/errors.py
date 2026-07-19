"""Error taxonomy (impl.md §Error model). Only the classes M1 needs live here;
the rest land with their owning workstream."""


class EchoError(Exception):
    """Base for every ECHO domain error."""


class ScoringError(EchoError):
    pass


class AxisCollapseAttempted(ScoringError):
    """Raised if any code path tries to average/merge the three axes into one number.
    The triple is transported and rendered unmerged; collapse is a bug, not a feature."""


class FeatureNotAllowlisted(ScoringError):
    """A credential proxy (or any un-vetted feature) tried to enter a score.

    Credential-blindness: raised the moment a non-allowlisted signal type reaches
    the scorer, so a school/employer/university name can never move a number.
    """

    def __init__(self, feature: str):
        super().__init__(
            f"feature '{feature}' is not on the scoring allowlist (credential-blindness)"
        )
        self.feature = feature
