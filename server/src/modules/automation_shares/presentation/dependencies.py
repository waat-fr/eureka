"""Wiring of the monthly question."""

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.database import get_db
from src.modules.audit_logs.domain.repositories.audit_log_repository import (
    AuditLogRepository,
)
from src.modules.audit_logs.presentation.repository import get_audit_log_repository
from src.modules.automation_shares.application.use_cases.answer_automation_share import (
    AnswerAutomationShareUseCase,
)
from src.modules.automation_shares.application.use_cases.get_automation_share_report import (
    GetAutomationShareReportUseCase,
)
from src.modules.automation_shares.application.use_cases.get_my_automation_share import (
    GetMyAutomationShareUseCase,
)
from src.modules.automation_shares.domain.repositories.automation_share_repository import (
    AutomationShareRepository,
)
from src.modules.automation_shares.infrastructure.database.repositories.automation_share_repository_impl import (
    SqlAutomationShareRepository,
)
from src.modules.users.domain.repositories.user_repository import UserRepository
from src.modules.users.presentation.dependencies import get_user_repository


def get_automation_share_repository(
    session: AsyncSession = Depends(get_db),
) -> AutomationShareRepository:
    return SqlAutomationShareRepository(session)


def get_my_automation_share_use_case(
    shares: AutomationShareRepository = Depends(get_automation_share_repository),
) -> GetMyAutomationShareUseCase:
    return GetMyAutomationShareUseCase(shares=shares)


def get_answer_automation_share_use_case(
    shares: AutomationShareRepository = Depends(get_automation_share_repository),
    users: UserRepository = Depends(get_user_repository),
    audit_logs: AuditLogRepository = Depends(get_audit_log_repository),
) -> AnswerAutomationShareUseCase:
    return AnswerAutomationShareUseCase(
        shares=shares, users=users, audit_logs=audit_logs
    )


def get_automation_share_report_use_case(
    shares: AutomationShareRepository = Depends(get_automation_share_repository),
    users: UserRepository = Depends(get_user_repository),
) -> GetAutomationShareReportUseCase:
    return GetAutomationShareReportUseCase(shares=shares, users=users)
