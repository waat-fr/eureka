"""Who spent how much time on a case, month by month."""

from src.modules.usages.application.dtos.usage_dtos import Reader, UsageTimeLine
from src.modules.usages.application.services.case_access import visible
from src.modules.usages.domain.repositories.usage_repositories import (
    UsageCaseRepository,
    UsageTimeRepository,
)
from src.modules.users.domain.repositories.user_repository import UserRepository


class ListUsageTimeUseCase:
    def __init__(
        self,
        cases: UsageCaseRepository,
        times: UsageTimeRepository,
        users: UserRepository,
    ) -> None:
        self._cases = cases
        self._times = times
        self._users = users

    async def execute(self, code: str, reader: Reader) -> list[UsageTimeLine]:
        case = await visible(self._cases, self._users, code, reader)
        assert case.id is not None
        people = {
            user.id: user for user in await self._users.list_all(include_inactive=True)
        }
        return [
            UsageTimeLine(
                user=people.get(entry.user_id),
                user_id=entry.user_id,
                month=entry.month,
                hours=entry.hours,
                note=entry.note,
            )
            for entry in await self._times.list_for_cases([case.id])
        ]
