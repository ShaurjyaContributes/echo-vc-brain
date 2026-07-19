"""CohortWatcher — accelerators, fellowships, and (per the amendment) university
innovation labs & entrepreneur programs. Membership is a selective-program signal and a
sourcing-graph edge. The university's name/region rides along as channel metadata only —
never a scoring feature (credential-blindness holds)."""

from datetime import datetime

from echo.core.enums import Tier
from echo.watchers.base import RawSignal

COHORT_KINDS = ("accelerator", "fellowship", "university_lab", "university_venture_program")


class CohortWatcher:
    WATCHER_ID = "cohorts"
    PRECISION_PRIOR = 0.70
    COST_UNITS = 1

    def external_id(self, item: dict) -> str:
        return f"cohort:{item['program']}:{item['member_handle']}"

    def to_signals(self, item: dict) -> list[RawSignal]:
        program = item["program"]  # e.g. "MIT delta v", channel metadata only
        return [
            RawSignal(
                watcher_id=self.WATCHER_ID,
                external_id=self.external_id(item),
                kind="cohort.member",
                actor_handle=item["member_handle"],
                actor_name=item.get("member_name"),
                geo=item.get("geo"),
                signal_type="selective_program_membership",
                tier=Tier.T2,
                independence_group=f"program:{program}",
                occurred_at=datetime.fromisoformat(item["joined_at"]),
                channel=program,
            )
        ]
