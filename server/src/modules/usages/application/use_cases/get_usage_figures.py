"""The figures of a month: hours given back, deployed cases, cases in test.

The hours read the P1 formula on the kept and recommended cases, with that
month's executions where the log holds any and the estimate elsewhere.
"""

from collections import defaultdict
from datetime import date

from src.modules.usages.application.dtos.usage_dtos import CaseGain, UsageFigures
from src.modules.usages.domain.entities.usage_case import Pole, UsageStatus
from src.modules.usages.domain.repositories.usage_repositories import (
    UsageCaseRepository,
    UsageExecutionRepository,
)
from src.modules.usages.domain.services.gain import case_gain
from src.shared.utils.months import first_day


class GetUsageFiguresUseCase:
    def __init__(
        self, cases: UsageCaseRepository, executions: UsageExecutionRepository
    ) -> None:
        self._cases = cases
        self._executions = executions

    async def execute(self, month: date) -> UsageFigures:
        month = first_day(month)
        cases = await self._cases.list_all()
        runs: dict[int, dict[str | None, int]] = defaultdict(dict)
        for tally in await self._executions.tally(None):
            if tally.month == month:
                runs[tally.case_id][tally.target_name] = tally.count

        deployed = [case for case in cases if case.status.is_deployed]
        gains = [
            CaseGain(
                code=case.code,
                name=case.name,
                hours=case_gain(case, runs.get(case.id or 0, {})),
                measured=bool(runs.get(case.id or 0)),
            )
            for case in deployed
        ]
        by_pole = {pole: 0 for pole in Pole}
        for case in deployed:
            by_pole[case.pole] += 1
        return UsageFigures(
            month=month,
            hours_given_back=sum(gain.hours for gain in gains),
            gains=sorted(gains, key=lambda gain: -gain.hours),
            deployed_by_pole=by_pole,
            in_test=[case for case in cases if case.status is UsageStatus.TESTING],
        )
