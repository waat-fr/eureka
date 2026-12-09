"""Wiring of the audit log reads."""

from fastapi import Depends

from src.modules.audit_logs.application.use_cases.list_audit_log import (
    ListAuditLogUseCase,
)
from src.modules.audit_logs.application.use_cases.list_user_audit_log import (
    ListUserAuditLogUseCase,
)
from src.modules.audit_logs.domain.repositories.audit_log_repository import (
    AuditLogRepository,
)
from src.modules.audit_logs.presentation.repository import get_audit_log_repository
from src.modules.usages.presentation.dependencies import get_usage_case_labels
from src.modules.users.domain.repositories.user_repository import UserRepository
from src.modules.users.presentation.dependencies import get_user_repository
from src.shared.ports.usage_case_labels import UsageCaseLabels


def get_user_audit_log_use_case(
    audit_logs: AuditLogRepository = Depends(get_audit_log_repository),
    users: UserRepository = Depends(get_user_repository),
    cases: UsageCaseLabels = Depends(get_usage_case_labels),
) -> ListUserAuditLogUseCase:
    return ListUserAuditLogUseCase(audit_logs=audit_logs, users=users, cases=cases)


def get_audit_log_use_case(
    audit_logs: AuditLogRepository = Depends(get_audit_log_repository),
    users: UserRepository = Depends(get_user_repository),
    cases: UsageCaseLabels = Depends(get_usage_case_labels),
) -> ListAuditLogUseCase:
    return ListAuditLogUseCase(audit_logs=audit_logs, users=users, cases=cases)
