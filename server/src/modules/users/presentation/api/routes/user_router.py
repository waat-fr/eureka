"""Teammate routes."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.database import get_db
from src.modules.api_keys.domain.entities.api_key import ApiKeyScope
from src.modules.api_keys.presentation.dependencies import Caller, open_to_machines
from src.modules.audit_logs.application.use_cases.list_user_audit_log import (
    ListUserAuditLogUseCase,
)
from src.modules.audit_logs.presentation.api.mappers.audit_log_mapper import (
    to_audit_log_page_response,
)
from src.modules.audit_logs.presentation.api.schemas.audit_log_schemas import (
    AuditLogPageResponse,
)
from src.modules.audit_logs.presentation.dependencies import get_user_audit_log_use_case
from src.modules.auth.presentation.dependencies import (
    get_current_manager,
    get_current_user,
    get_signed_in_user,
)
from src.modules.users.application.dtos.user_dto import (
    ChangeRoleCommand,
    SetUserActiveCommand,
    UpdateUserIdentityCommand,
)
from src.modules.users.application.use_cases.change_user_role import (
    ChangeUserRoleUseCase,
)
from src.modules.users.application.use_cases.list_users import ListUsersUseCase
from src.modules.users.application.use_cases.set_user_active import SetUserActiveUseCase
from src.modules.users.application.use_cases.update_user_identity import (
    UpdateUserIdentityUseCase,
)
from src.modules.users.domain.entities.user import User
from src.modules.users.presentation.api.mappers.user_mapper import to_user_response
from src.modules.users.presentation.api.schemas.user_schemas import (
    ChangeRoleRequest,
    SetActiveRequest,
    UpdateUserIdentityRequest,
    UserResponse,
)
from src.modules.users.presentation.dependencies import (
    get_change_role_use_case,
    get_list_users_use_case,
    get_set_user_active_use_case,
    get_update_user_identity_use_case,
)

router = APIRouter(prefix="/users", tags=["users"])

#: The directory a machine may read. Reading only: a role and an activation are
#: a manager's gestures, and a key carries no role — opening them to one would
#: hand a machine the very power the design refuses it.
directory_reader = open_to_machines(ApiKeyScope.USERS_READ)


@router.get("/me", response_model=UserResponse, operation_id="getMe")
async def get_me(current_user: User = Depends(get_signed_in_user)) -> UserResponse:
    """Who is signed in, as provisioned from Entra.

    The one route of this module open to a guest, and it has to be: it is
    how the screen learns whose account it is drawing, and somebody who could
    not read their own name would be shown a blank page. It hands back that
    account and never another.
    """
    return to_user_response(current_user)


@router.get("", response_model=list[UserResponse], operation_id="listUsers")
async def list_users(
    include_inactive: bool = Query(default=False),
    _: Caller = Depends(directory_reader),
    use_case: ListUsersUseCase = Depends(get_list_users_use_case),
) -> list[UserResponse]:
    """Lists the teammates."""
    users = await use_case.execute(include_inactive=include_inactive)
    return [to_user_response(user) for user in users]


@router.get(
    "/{user_id}/audit",
    response_model=AuditLogPageResponse,
    operation_id="listUserAuditLog",
)
async def list_user_audit_log(
    user_id: int,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    _: User = Depends(get_current_user),
    use_case: ListUserAuditLogUseCase = Depends(get_user_audit_log_use_case),
) -> AuditLogPageResponse:
    """Everything the register holds on a teammate, most recent first.

    Open to the whole team: a log only some may read would be a weaker promise
    than the register makes.
    """
    return to_audit_log_page_response(
        await use_case.execute(user_id=user_id, limit=limit, offset=offset)
    )


@router.patch(
    "/{user_id}/role", response_model=UserResponse, operation_id="changeUserRole"
)
async def change_role(
    user_id: int,
    payload: ChangeRoleRequest,
    manager: User = Depends(get_current_manager),
    use_case: ChangeUserRoleUseCase = Depends(get_change_role_use_case),
    session: AsyncSession = Depends(get_db),
) -> UserResponse:
    """Changes a teammate's role. Managers only."""
    assert manager.id is not None
    user = await use_case.execute(
        ChangeRoleCommand(
            actor_id=manager.id, target_user_id=user_id, role=payload.role
        )
    )
    await session.commit()
    return to_user_response(user)


@router.patch(
    "/{user_id}/actif", response_model=UserResponse, operation_id="setUserActive"
)
async def set_active(
    user_id: int,
    payload: SetActiveRequest,
    manager: User = Depends(get_current_manager),
    use_case: SetUserActiveUseCase = Depends(get_set_user_active_use_case),
    session: AsyncSession = Depends(get_db),
) -> UserResponse:
    """Cuts off or restores a teammate's access. Managers only."""
    assert manager.id is not None
    user = await use_case.execute(
        SetUserActiveCommand(
            actor_id=manager.id, target_user_id=user_id, is_active=payload.is_active
        )
    )
    await session.commit()
    return to_user_response(user)


@router.patch(
    "/{user_id}/identity",
    response_model=UserResponse,
    operation_id="updateUserIdentity",
)
async def update_identity(
    user_id: int,
    payload: UpdateUserIdentityRequest,
    manager: User = Depends(get_current_manager),
    use_case: UpdateUserIdentityUseCase = Depends(get_update_user_identity_use_case),
    session: AsyncSession = Depends(get_db),
) -> UserResponse:
    """Gives away who a teammate is, and where they work. Managers only."""
    assert manager.id is not None
    user = await use_case.execute(
        UpdateUserIdentityCommand(
            actor_id=manager.id,
            target_user_id=user_id,
            first_name=payload.first_name,
            last_name=payload.last_name,
            department=payload.department,
            team=payload.team,
        )
    )
    await session.commit()
    return to_user_response(user)
