"""The cases a reader may see: all of them for a manager, theirs for a champion."""

from src.modules.usages.application.dtos.usage_dtos import Reader, UsageCaseView
from src.modules.usages.application.services.case_access import CaseViews
from src.modules.usages.domain.repositories.usage_repositories import (
    UsageCaseRepository,
)
from src.modules.users.domain.repositories.user_repository import UserRepository


class ListUsageCasesUseCase:
    def __init__(
        self, cases: UsageCaseRepository, users: UserRepository, views: CaseViews
    ) -> None:
        self._cases = cases
        self._users = users
        self._views = views

    async def execute(self, reader: Reader) -> list[UsageCaseView]:
        if reader.is_machine:
            return await self._views.many(await self._cases.list_all())
        user = await self._users.get_by_id(reader.user_id)
        if user is None:
            return []
        if user.is_manager:
            cases = await self._cases.list_all()
        else:
            cases = await self._cases.list_for_member(reader.user_id)
        return await self._views.many(cases)
