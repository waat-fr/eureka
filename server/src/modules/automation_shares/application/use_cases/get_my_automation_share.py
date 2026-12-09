"""What the screen asks a champion this month, and what they already said."""

from src.modules.automation_shares.application.dtos.automation_share_dtos import (
    MyAutomationShare,
)
from src.modules.automation_shares.domain.repositories.automation_share_repository import (
    AutomationShareRepository,
)
from src.modules.users.domain.entities.user import Role, User
from src.shared.utils import clock
from src.shared.utils.months import first_day


class GetMyAutomationShareUseCase:
    def __init__(self, shares: AutomationShareRepository) -> None:
        self._shares = shares

    async def execute(self, user: User) -> MyAutomationShare:
        month = first_day(clock.today())
        asked = user.role is Role.TEAMMATE and user.is_active
        found = (
            await self._shares.get(user.id, month)
            if asked and user.id is not None
            else None
        )
        return MyAutomationShare(
            month=month,
            share=None if found is None else found.share,
            answered_at=None if found is None else found.answered_at,
            asked=asked,
        )
