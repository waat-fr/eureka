"""The teams a case serves, replaced as the screen lists them."""

from src.modules.audit_logs.domain.entities.audit_log import AuditAction, AuditLog
from src.modules.audit_logs.domain.repositories.audit_log_repository import (
    AuditLogRepository,
)
from src.modules.usages.application.dtos.usage_dtos import (
    TargetsReplacement,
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


class ReplaceUsageTargetsUseCase:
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

    async def execute(self, command: TargetsReplacement) -> UsageCaseView:
        await manager(self._users, command.actor_id)
        case = await found(self._cases, command.code)
        before = [target.name for target in case.targets]
        case.replace_targets(command.targets)
        await self._cases.update(case)
        await self._audit_logs.add(
            AuditLog(
                action=AuditAction.USAGE_TARGETS_UPDATE,
                actor_id=command.actor_id,
                at=clock.now(),
                old_value=", ".join(before) or None,
                new_value=", ".join(t.name for t in case.targets) or None,
                payload={"code": case.code},
                usage_case_id=case.id,
            )
        )
        return await self._views.one(case)
