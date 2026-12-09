"""One case, as its sheet reads it."""

from src.modules.usages.application.dtos.usage_dtos import Reader, UsageCaseView
from src.modules.usages.application.services.case_access import CaseViews, visible
from src.modules.usages.domain.repositories.usage_repositories import (
    UsageCaseRepository,
)
from src.modules.users.domain.repositories.user_repository import UserRepository


class GetUsageCaseUseCase:
    def __init__(
        self, cases: UsageCaseRepository, users: UserRepository, views: CaseViews
    ) -> None:
        self._cases = cases
        self._users = users
        self._views = views

    async def execute(self, code: str, reader: Reader) -> UsageCaseView:
        case = await visible(self._cases, self._users, code, reader)
        return await self._views.one(case)
