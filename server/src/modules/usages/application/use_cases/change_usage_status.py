"""The super champion moves a case, and says why."""

from src.modules.audit_logs.domain.entities.audit_log import AuditAction, AuditLog
from src.modules.audit_logs.domain.repositories.audit_log_repository import (
    AuditLogRepository,
)
from src.modules.usages.application.dtos.usage_dtos import (
    ChangeUsageStatusCommand,
    UsageCaseView,
)
from src.modules.usages.application.services.case_access import (
    CaseViews,
    found,
    manager,
)
from src.modules.usages.domain.repositories.usage_repositories import (
    UsageCaseRepository,
)
from src.modules.users.domain.repositories.user_repository import UserRepository
from src.shared.utils import clock


class ChangeUsageStatusUseCase:
    def __init__(
        self,
        cases: UsageCaseRepository,
        users: UserRepository,
        audit_logs: AuditLogRepository,
        views: CaseViews,
    ) -> None:
        self._cases = cases
        self._users = users
        self._audit_logs = audit_logs
        self._views = views

    async def execute(self, command: ChangeUsageStatusCommand) -> UsageCaseView:
        await manager(self._users, command.actor_id)
        case = await found(self._cases, command.code)
        into = (
            None
            if command.merged_into is None
            else await found(self._cases, command.merged_into)
        )

        now = clock.now()
        previous = case.change_status(
            command.status, command.reason, command.actor_id, now, merged_into=into
        )
        await self._cases.update(case)
        if into is not None:
            await self._cases.update(into)

        await self._audit_logs.add(
            AuditLog(
                action=AuditAction.USAGE_STATUS_CHANGE,
                actor_id=command.actor_id,
                at=now,
                old_value=previous.value,
                new_value=case.status.value,
                payload={
                    "code": case.code,
                    "reason": command.reason.strip(),
                    **({"merged_into": into.code} if into is not None else {}),
                },
                usage_case_id=case.id,
            )
        )
        return await self._views.one(case)
