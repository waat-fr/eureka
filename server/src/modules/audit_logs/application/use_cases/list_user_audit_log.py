"""Reading back everything one teammate's id appears on."""

from src.modules.audit_logs.application.dtos.audit_log_dto import AuditLogPage
from src.modules.audit_logs.application.services.signing import sign
from src.modules.audit_logs.domain.repositories.audit_log_repository import (
    AuditLogRepository,
)
from src.modules.users.domain.repositories.user_repository import UserRepository
from src.shared.ports.usage_case_labels import UsageCaseLabels


class ListUserAuditLogUseCase:
    """One person's log, most recent first, one page at a time.

    What they did and what was done to them sit together on purpose: a panel
    that showed only their own gestures would leave out the day their role was
    changed, and one that showed only the changes made to them would leave out
    the keys they minted. Both are what somebody opening the panel came to
    find. Length is met by paging, never by filtering.
    """

    def __init__(
        self,
        audit_logs: AuditLogRepository,
        users: UserRepository,
        cases: UsageCaseLabels | None = None,
    ) -> None:
        self._audit_logs = audit_logs
        self._users = users
        self._cases = cases

    async def execute(self, user_id: int, limit: int, offset: int) -> AuditLogPage:
        logs = await self._audit_logs.list_for_user(user_id, limit, offset)
        return AuditLogPage(
            entries=await sign(logs, self._users, self._cases),
            total=await self._audit_logs.count_for_user(user_id),
        )
