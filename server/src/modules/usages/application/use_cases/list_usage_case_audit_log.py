"""A case's own journal: every gesture made on it, most recent first."""

from src.modules.audit_logs.application.dtos.audit_log_dto import AuditLogPage
from src.modules.audit_logs.application.services.signing import sign
from src.modules.audit_logs.domain.repositories.audit_log_repository import (
    AuditLogRepository,
)
from src.modules.usages.application.dtos.usage_dtos import Reader
from src.modules.usages.application.services.case_access import visible
from src.modules.usages.domain.repositories.usage_repositories import (
    UsageCaseRepository,
)
from src.modules.users.domain.repositories.user_repository import UserRepository
from src.shared.ports.usage_case_labels import UsageCaseLabels


class ListUsageCaseAuditLogUseCase:
    def __init__(
        self,
        cases: UsageCaseRepository,
        audit_logs: AuditLogRepository,
        users: UserRepository,
        labels: UsageCaseLabels | None = None,
    ) -> None:
        self._cases = cases
        self._audit_logs = audit_logs
        self._users = users
        self._labels = labels

    async def execute(
        self, code: str, reader: Reader, limit: int, offset: int
    ) -> AuditLogPage:
        case = await visible(self._cases, self._users, code, reader)
        assert case.id is not None
        logs = await self._audit_logs.list_for_usage_case(case.id, limit, offset)
        return AuditLogPage(
            entries=await sign(logs, self._users, self._labels),
            total=await self._audit_logs.count_for_usage_case(case.id),
        )
