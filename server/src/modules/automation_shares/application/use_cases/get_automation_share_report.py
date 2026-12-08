"""A month's answers, for the super champion."""

from datetime import date

from src.modules.automation_shares.application.dtos.automation_share_dtos import (
    AutomationShareReport,
    SignedShare,
)
from src.modules.automation_shares.domain.repositories.automation_share_repository import (
    AutomationShareRepository,
)
from src.modules.users.domain.entities.user import Role
from src.modules.users.domain.repositories.user_repository import UserRepository
from src.shared.utils.months import first_day


class GetAutomationShareReportUseCase:
    def __init__(
        self, shares: AutomationShareRepository, users: UserRepository
    ) -> None:
        self._shares = shares
        self._users = users

    async def execute(self, month: date) -> AutomationShareReport:
        month = first_day(month)
        people = {
            user.id: user for user in await self._users.list_all(include_inactive=True)
        }
        champions = [
            user
            for user in people.values()
            if user.is_active and user.role is Role.TEAMMATE
        ]
        answers = sorted(
            await self._shares.list_for_month(month),
            key=lambda share: share.answered_at,
        )
        return AutomationShareReport(
            month=month,
            champions=len(champions),
            answers=[
                SignedShare(user=people.get(share.user_id), share=share)
                for share in answers
            ],
        )
