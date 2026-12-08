"""Wiring of the use cases module."""

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.database import get_db
from src.modules.api_keys.domain.repositories.api_key_repository import ApiKeyRepository
from src.modules.api_keys.infrastructure.database.repositories.api_key_repository_impl import (
    SqlApiKeyRepository,
)
from src.modules.audit_logs.domain.repositories.audit_log_repository import (
    AuditLogRepository,
)
from src.modules.audit_logs.presentation.repository import get_audit_log_repository
from src.modules.usages.application.services.case_access import CaseViews
from src.modules.usages.application.use_cases.change_usage_status import (
    ChangeUsageStatusUseCase,
)
from src.modules.usages.application.use_cases.declare_usage_time import (
    DeclareUsageTimeUseCase,
)
from src.modules.usages.application.use_cases.file_usage_case import (
    FileUsageCaseUseCase,
)
from src.modules.usages.application.use_cases.get_usage_case import GetUsageCaseUseCase
from src.modules.usages.application.use_cases.get_usage_figures import (
    GetUsageFiguresUseCase,
)
from src.modules.usages.application.use_cases.list_usage_case_audit_log import (
    ListUsageCaseAuditLogUseCase,
)
from src.modules.usages.application.use_cases.list_usage_case_keys import (
    ListUsageCaseKeysUseCase,
)
from src.modules.usages.application.use_cases.list_usage_cases import (
    ListUsageCasesUseCase,
)
from src.modules.usages.application.use_cases.list_usage_time import (
    ListUsageTimeUseCase,
)
from src.modules.usages.application.use_cases.mint_usage_case_key import (
    MintUsageCaseKeyUseCase,
)
from src.modules.usages.application.use_cases.record_usage_execution import (
    RecordUsageExecutionUseCase,
)
from src.modules.usages.application.use_cases.replace_usage_targets import (
    ReplaceUsageTargetsUseCase,
)
from src.modules.usages.application.use_cases.update_usage_case import (
    UpdateUsageCaseUseCase,
)
from src.modules.usages.domain.repositories.usage_repositories import (
    UsageCaseRepository,
    UsageExecutionRepository,
    UsageTimeRepository,
)
from src.modules.usages.infrastructure.database.repositories.usage_repositories_impl import (
    SqlUsageCaseLabels,
    SqlUsageCaseRepository,
    SqlUsageExecutionRepository,
    SqlUsageTimeRepository,
)
from src.modules.users.domain.repositories.user_repository import UserRepository
from src.modules.users.presentation.dependencies import get_user_repository
from src.shared.ports.usage_case_labels import UsageCaseLabels


def get_usage_case_repository(
    session: AsyncSession = Depends(get_db),
) -> UsageCaseRepository:
    return SqlUsageCaseRepository(session)


def get_usage_execution_repository(
    session: AsyncSession = Depends(get_db),
) -> UsageExecutionRepository:
    return SqlUsageExecutionRepository(session)


def get_usage_time_repository(
    session: AsyncSession = Depends(get_db),
) -> UsageTimeRepository:
    return SqlUsageTimeRepository(session)


def get_api_key_repository(
    session: AsyncSession = Depends(get_db),
) -> ApiKeyRepository:
    """The keys, read here rather than from the api_keys wiring, which reads this."""
    return SqlApiKeyRepository(session)


def get_usage_case_labels(
    session: AsyncSession = Depends(get_db),
) -> UsageCaseLabels:
    """Names a use case wherever another module mentions one."""
    return SqlUsageCaseLabels(session)


def get_case_views(
    cases: UsageCaseRepository = Depends(get_usage_case_repository),
    executions: UsageExecutionRepository = Depends(get_usage_execution_repository),
    times: UsageTimeRepository = Depends(get_usage_time_repository),
    users: UserRepository = Depends(get_user_repository),
) -> CaseViews:
    return CaseViews(cases=cases, executions=executions, times=times, users=users)


def get_list_usage_cases_use_case(
    cases: UsageCaseRepository = Depends(get_usage_case_repository),
    users: UserRepository = Depends(get_user_repository),
    views: CaseViews = Depends(get_case_views),
) -> ListUsageCasesUseCase:
    return ListUsageCasesUseCase(cases=cases, users=users, views=views)


def get_usage_case_use_case(
    cases: UsageCaseRepository = Depends(get_usage_case_repository),
    users: UserRepository = Depends(get_user_repository),
    views: CaseViews = Depends(get_case_views),
) -> GetUsageCaseUseCase:
    return GetUsageCaseUseCase(cases=cases, users=users, views=views)


def get_file_usage_case_use_case(
    cases: UsageCaseRepository = Depends(get_usage_case_repository),
    users: UserRepository = Depends(get_user_repository),
    audit_logs: AuditLogRepository = Depends(get_audit_log_repository),
    views: CaseViews = Depends(get_case_views),
) -> FileUsageCaseUseCase:
    return FileUsageCaseUseCase(
        cases=cases, users=users, audit_logs=audit_logs, views=views
    )


def get_update_usage_case_use_case(
    cases: UsageCaseRepository = Depends(get_usage_case_repository),
    users: UserRepository = Depends(get_user_repository),
    audit_logs: AuditLogRepository = Depends(get_audit_log_repository),
    views: CaseViews = Depends(get_case_views),
) -> UpdateUsageCaseUseCase:
    return UpdateUsageCaseUseCase(
        cases=cases, users=users, audit_logs=audit_logs, views=views
    )


def get_change_usage_status_use_case(
    cases: UsageCaseRepository = Depends(get_usage_case_repository),
    users: UserRepository = Depends(get_user_repository),
    audit_logs: AuditLogRepository = Depends(get_audit_log_repository),
    views: CaseViews = Depends(get_case_views),
) -> ChangeUsageStatusUseCase:
    return ChangeUsageStatusUseCase(
        cases=cases, users=users, audit_logs=audit_logs, views=views
    )


def get_replace_usage_targets_use_case(
    cases: UsageCaseRepository = Depends(get_usage_case_repository),
    users: UserRepository = Depends(get_user_repository),
    audit_logs: AuditLogRepository = Depends(get_audit_log_repository),
    views: CaseViews = Depends(get_case_views),
) -> ReplaceUsageTargetsUseCase:
    return ReplaceUsageTargetsUseCase(
        cases=cases, users=users, audit_logs=audit_logs, views=views
    )


def get_declare_usage_time_use_case(
    cases: UsageCaseRepository = Depends(get_usage_case_repository),
    times: UsageTimeRepository = Depends(get_usage_time_repository),
    users: UserRepository = Depends(get_user_repository),
    audit_logs: AuditLogRepository = Depends(get_audit_log_repository),
) -> DeclareUsageTimeUseCase:
    return DeclareUsageTimeUseCase(
        cases=cases, times=times, users=users, audit_logs=audit_logs
    )


def get_list_usage_time_use_case(
    cases: UsageCaseRepository = Depends(get_usage_case_repository),
    times: UsageTimeRepository = Depends(get_usage_time_repository),
    users: UserRepository = Depends(get_user_repository),
) -> ListUsageTimeUseCase:
    return ListUsageTimeUseCase(cases=cases, times=times, users=users)


def get_record_usage_execution_use_case(
    cases: UsageCaseRepository = Depends(get_usage_case_repository),
    executions: UsageExecutionRepository = Depends(get_usage_execution_repository),
    users: UserRepository = Depends(get_user_repository),
) -> RecordUsageExecutionUseCase:
    return RecordUsageExecutionUseCase(cases=cases, executions=executions, users=users)


def get_usage_case_audit_log_use_case(
    cases: UsageCaseRepository = Depends(get_usage_case_repository),
    audit_logs: AuditLogRepository = Depends(get_audit_log_repository),
    users: UserRepository = Depends(get_user_repository),
    labels: UsageCaseLabels = Depends(get_usage_case_labels),
) -> ListUsageCaseAuditLogUseCase:
    return ListUsageCaseAuditLogUseCase(
        cases=cases, audit_logs=audit_logs, users=users, labels=labels
    )


def get_usage_figures_use_case(
    cases: UsageCaseRepository = Depends(get_usage_case_repository),
    executions: UsageExecutionRepository = Depends(get_usage_execution_repository),
) -> GetUsageFiguresUseCase:
    return GetUsageFiguresUseCase(cases=cases, executions=executions)


def get_mint_usage_case_key_use_case(
    cases: UsageCaseRepository = Depends(get_usage_case_repository),
    keys: ApiKeyRepository = Depends(get_api_key_repository),
    users: UserRepository = Depends(get_user_repository),
    audit_logs: AuditLogRepository = Depends(get_audit_log_repository),
) -> MintUsageCaseKeyUseCase:
    return MintUsageCaseKeyUseCase(
        cases=cases, keys=keys, users=users, audit_logs=audit_logs
    )


def get_list_usage_case_keys_use_case(
    cases: UsageCaseRepository = Depends(get_usage_case_repository),
    keys: ApiKeyRepository = Depends(get_api_key_repository),
    users: UserRepository = Depends(get_user_repository),
) -> ListUsageCaseKeysUseCase:
    return ListUsageCaseKeysUseCase(cases=cases, keys=keys, users=users)
