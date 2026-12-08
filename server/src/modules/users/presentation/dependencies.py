"""Wiring of the teammate use cases."""

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.database import get_db
from src.modules.audit_logs.domain.repositories.audit_log_repository import (
    AuditLogRepository,
)
from src.modules.audit_logs.presentation.repository import get_audit_log_repository
from src.modules.users.application.use_cases.change_user_role import (
    ChangeUserRoleUseCase,
)
from src.modules.users.application.use_cases.list_users import ListUsersUseCase
from src.modules.users.application.use_cases.set_user_active import SetUserActiveUseCase
from src.modules.users.application.use_cases.update_user_identity import (
    UpdateUserIdentityUseCase,
)
from src.modules.users.domain.repositories.user_repository import UserRepository
from src.modules.users.infrastructure.database.repositories.user_repository_impl import (
    SqlUserRepository,
)


def get_user_repository(session: AsyncSession = Depends(get_db)) -> UserRepository:
    """The one provider of the user directory, whatever module asks for it."""
    return SqlUserRepository(session)


def get_list_users_use_case(
    users: UserRepository = Depends(get_user_repository),
) -> ListUsersUseCase:
    return ListUsersUseCase(users=users)


def get_change_role_use_case(
    users: UserRepository = Depends(get_user_repository),
    audit_logs: AuditLogRepository = Depends(get_audit_log_repository),
) -> ChangeUserRoleUseCase:
    return ChangeUserRoleUseCase(users=users, audit_logs=audit_logs)


def get_set_user_active_use_case(
    users: UserRepository = Depends(get_user_repository),
    audit_logs: AuditLogRepository = Depends(get_audit_log_repository),
) -> SetUserActiveUseCase:
    return SetUserActiveUseCase(users=users, audit_logs=audit_logs)


def get_update_user_identity_use_case(
    users: UserRepository = Depends(get_user_repository),
    audit_logs: AuditLogRepository = Depends(get_audit_log_repository),
) -> UpdateUserIdentityUseCase:
    return UpdateUserIdentityUseCase(users=users, audit_logs=audit_logs)
