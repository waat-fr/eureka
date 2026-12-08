"""A champion says how much of the month went to automation.

The champions alone answer: the question is about the time the programme
takes out of their own job. The current month, or the one before for whoever
answers late — never further back, where the answer would be a guess.
"""

from src.modules.audit_logs.domain.entities.audit_log import AuditAction, AuditLog
from src.modules.audit_logs.domain.repositories.audit_log_repository import (
    AuditLogRepository,
)
from src.modules.automation_shares.application.dtos.automation_share_dtos import (
    AnswerAutomationShareCommand,
)
from src.modules.automation_shares.domain.entities.automation_share import (
    AutomationShare,
    answerable_months,
)
from src.modules.automation_shares.domain.repositories.automation_share_repository import (
    AutomationShareRepository,
)
from src.modules.users.domain.entities.user import Role
from src.modules.users.domain.repositories.user_repository import UserRepository
from src.shared.exceptions.domain_exceptions import (
    ForbiddenActionError,
    ValidationError,
)
from src.shared.utils import clock
from src.shared.utils.months import first_day, month_key


class AnswerAutomationShareUseCase:
    def __init__(
        self,
        shares: AutomationShareRepository,
        users: UserRepository,
        audit_logs: AuditLogRepository,
    ) -> None:
        self._shares = shares
        self._users = users
        self._audit_logs = audit_logs

    async def execute(self, command: AnswerAutomationShareCommand) -> AutomationShare:
        actor = await self._users.get_by_id(command.actor_id)
        if actor is None or not actor.is_active or actor.role is not Role.TEAMMATE:
            raise ForbiddenActionError("Only a champion answers this question.")
        month = first_day(command.month)
        if month not in answerable_months(clock.today()):
            raise ValidationError(
                "Only this month, or the one before, can still be answered."
            )

        now = clock.now()
        previous = await self._shares.get(command.actor_id, month)
        share = await self._shares.upsert(
            AutomationShare(
                id=None,
                user_id=command.actor_id,
                month=month,
                share=command.share,
                answered_at=now,
            )
        )
        await self._audit_logs.add(
            AuditLog(
                action=AuditAction.AUTOMATION_SHARE_ANSWER,
                actor_id=command.actor_id,
                at=now,
                old_value=None if previous is None else str(previous.share),
                new_value=str(share.share),
                payload={"month": month_key(month)},
            )
        )
        return share
