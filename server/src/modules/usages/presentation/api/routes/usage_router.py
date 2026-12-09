"""Routes of the use cases.

A champion reads and files their own sheets; the super champion — a manager —
reads every one, qualifies, decides and measures. A machine reads with
`usages:read` and logs runs with `usages:write`, as the key's owner.
"""

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.database import get_db
from src.modules.api_keys.domain.entities.api_key import ApiKeyScope
from src.modules.api_keys.presentation.api.mappers.api_key_mapper import (
    to_api_key_response,
)
from src.modules.api_keys.presentation.api.schemas.api_key_schemas import (
    ApiKeyResponse,
    MintedApiKeyResponse,
)
from src.modules.api_keys.presentation.dependencies import Caller, open_to_machines
from src.modules.audit_logs.presentation.api.mappers.audit_log_mapper import (
    to_audit_log_page_response,
)
from src.modules.audit_logs.presentation.api.schemas.audit_log_schemas import (
    AuditLogPageResponse,
)
from src.modules.auth.presentation.dependencies import (
    get_contributor,
    get_current_manager,
)
from src.modules.usages.application.dtos.usage_dtos import (
    ChangeUsageStatusCommand,
    DeclareUsageTimeCommand,
    FileUsageCaseCommand,
    MintUsageCaseKeyCommand,
    Reader,
    RecordUsageExecutionCommand,
    TargetsReplacement,
)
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
from src.modules.usages.domain.entities.usage_execution import ExecutionSource
from src.modules.usages.presentation.api.mappers.usage_mapper import (
    to_execution_response,
    to_patch,
    to_target,
    to_time_entry_response,
    to_usage_case_response,
)
from src.modules.usages.presentation.api.schemas.usage_schemas import (
    ChangeUsageStatusRequest,
    CreateUsageCaseRequest,
    DeclareUsageTimeRequest,
    MintUsageCaseKeyRequest,
    RecordUsageExecutionRequest,
    UpdateUsageCaseRequest,
    UsageCaseResponse,
    UsageExecutionResponse,
    UsageTarget,
    UsageTimeEntryResponse,
)
from src.modules.usages.presentation.dependencies import (
    get_change_usage_status_use_case,
    get_declare_usage_time_use_case,
    get_file_usage_case_use_case,
    get_list_usage_case_keys_use_case,
    get_list_usage_cases_use_case,
    get_list_usage_time_use_case,
    get_mint_usage_case_key_use_case,
    get_record_usage_execution_use_case,
    get_replace_usage_targets_use_case,
    get_update_usage_case_use_case,
    get_usage_case_audit_log_use_case,
    get_usage_case_use_case,
)
from src.modules.users.domain.entities.user import User
from src.shared.utils import clock
from src.shared.utils.months import parse_month

router = APIRouter(prefix="/usages", tags=["usages"])

#: A report, a dashboard, a skill reading its own sheet.
usages_reader = open_to_machines(ApiKeyScope.USAGES_READ)
#: A skill or an automation logging its runs.
usages_writer = open_to_machines(ApiKeyScope.USAGES_WRITE)


def _reader(caller: Caller) -> Reader:
    return Reader(user_id=caller.actor_id, is_machine=caller.is_machine)


@router.get("", response_model=list[UsageCaseResponse], operation_id="listUsageCases")
async def list_usage_cases(
    caller: Caller = Depends(usages_reader),
    use_case: ListUsageCasesUseCase = Depends(get_list_usage_cases_use_case),
) -> list[UsageCaseResponse]:
    """Every case for a manager or a key; a champion's own for a champion."""
    return [
        to_usage_case_response(view) for view in await use_case.execute(_reader(caller))
    ]


@router.post(
    "",
    response_model=UsageCaseResponse,
    status_code=status.HTTP_201_CREATED,
    operation_id="createUsageCase",
)
async def create_usage_case(
    payload: CreateUsageCaseRequest,
    user: User = Depends(get_contributor),
    use_case: FileUsageCaseUseCase = Depends(get_file_usage_case_use_case),
    session: AsyncSession = Depends(get_db),
) -> UsageCaseResponse:
    """Hands in an entry sheet. A need waits, a case in place is reported."""
    assert user.id is not None
    view = await use_case.execute(
        FileUsageCaseCommand(
            actor_id=user.id,
            kind=payload.kind,
            pole=payload.pole,
            entry=payload.entry.model_dump(mode="json"),
            champion_id=payload.champion_id,
            name=payload.name,
        )
    )
    await session.commit()
    return to_usage_case_response(view)


@router.get("/{code}", response_model=UsageCaseResponse, operation_id="getUsageCase")
async def get_usage_case(
    code: str,
    caller: Caller = Depends(usages_reader),
    use_case: GetUsageCaseUseCase = Depends(get_usage_case_use_case),
) -> UsageCaseResponse:
    return to_usage_case_response(await use_case.execute(code, _reader(caller)))


@router.patch(
    "/{code}", response_model=UsageCaseResponse, operation_id="updateUsageCase"
)
async def update_usage_case(
    code: str,
    payload: UpdateUsageCaseRequest,
    manager: User = Depends(get_current_manager),
    use_case: UpdateUsageCaseUseCase = Depends(get_update_usage_case_use_case),
    session: AsyncSession = Depends(get_db),
) -> UsageCaseResponse:
    """Changes the fields sent, and only those."""
    assert manager.id is not None
    view = await use_case.execute(manager.id, code, to_patch(payload))
    await session.commit()
    return to_usage_case_response(view)


@router.post(
    "/{code}/status",
    response_model=UsageCaseResponse,
    operation_id="changeUsageCaseStatus",
)
async def change_usage_case_status(
    code: str,
    payload: ChangeUsageStatusRequest,
    manager: User = Depends(get_current_manager),
    use_case: ChangeUsageStatusUseCase = Depends(get_change_usage_status_use_case),
    session: AsyncSession = Depends(get_db),
) -> UsageCaseResponse:
    """Moves the case, with the reason. A merge names the case it folds into."""
    assert manager.id is not None
    view = await use_case.execute(
        ChangeUsageStatusCommand(
            actor_id=manager.id,
            code=code,
            status=payload.status,
            reason=payload.reason,
            merged_into=payload.merged_into,
        )
    )
    await session.commit()
    return to_usage_case_response(view)


@router.put(
    "/{code}/targets",
    response_model=UsageCaseResponse,
    operation_id="replaceUsageCaseTargets",
)
async def replace_usage_case_targets(
    code: str,
    payload: list[UsageTarget],
    manager: User = Depends(get_current_manager),
    use_case: ReplaceUsageTargetsUseCase = Depends(get_replace_usage_targets_use_case),
    session: AsyncSession = Depends(get_db),
) -> UsageCaseResponse:
    """Replaces the whole list of targets with the one sent."""
    assert manager.id is not None
    view = await use_case.execute(
        TargetsReplacement(
            actor_id=manager.id,
            code=code,
            targets=[to_target(target) for target in payload],
        )
    )
    await session.commit()
    return to_usage_case_response(view)


@router.get(
    "/{code}/time",
    response_model=list[UsageTimeEntryResponse],
    operation_id="listUsageCaseTime",
)
async def list_usage_case_time(
    code: str,
    caller: Caller = Depends(usages_reader),
    use_case: ListUsageTimeUseCase = Depends(get_list_usage_time_use_case),
) -> list[UsageTimeEntryResponse]:
    """Who spent how much on the case, month by month."""
    lines = await use_case.execute(code, _reader(caller))
    return [to_time_entry_response(line) for line in lines]


@router.put(
    "/{code}/time",
    response_model=UsageTimeEntryResponse,
    operation_id="declareUsageCaseTime",
)
async def declare_usage_case_time(
    code: str,
    payload: DeclareUsageTimeRequest,
    user: User = Depends(get_contributor),
    use_case: DeclareUsageTimeUseCase = Depends(get_declare_usage_time_use_case),
    session: AsyncSession = Depends(get_db),
) -> UsageTimeEntryResponse:
    """Declares one's own month on the case, replacing what was declared."""
    assert user.id is not None
    line = await use_case.execute(
        DeclareUsageTimeCommand(
            actor_id=user.id,
            code=code,
            month=parse_month(payload.month),
            hours=payload.hours,
            note=payload.note,
        )
    )
    await session.commit()
    return to_time_entry_response(line)


@router.post(
    "/{code}/executions",
    response_model=UsageExecutionResponse,
    status_code=status.HTTP_201_CREATED,
    operation_id="recordUsageExecution",
)
async def record_usage_execution(
    code: str,
    payload: RecordUsageExecutionRequest,
    caller: Caller = Depends(usages_writer),
    use_case: RecordUsageExecutionUseCase = Depends(
        get_record_usage_execution_use_case
    ),
    session: AsyncSession = Depends(get_db),
) -> UsageExecutionResponse:
    """Logs runs: a skill with its key, or a manager by hand."""
    recorded = await use_case.execute(
        RecordUsageExecutionCommand(
            actor_id=caller.actor_id,
            code=code,
            source=(
                ExecutionSource.API_KEY if caller.is_machine else ExecutionSource.HUMAN
            ),
            count=payload.count,
            occurred_on=payload.occurred_on,
            target_name=payload.target_name,
            api_key_id=None if caller.key is None else caller.key.id,
            key_case_id=None if caller.key is None else caller.key.usage_case_id,
            key_target_name=None if caller.key is None else caller.key.target_name,
        )
    )
    await session.commit()
    return to_execution_response(recorded)


@router.get(
    "/{code}/audit",
    response_model=AuditLogPageResponse,
    operation_id="listUsageCaseAuditLog",
)
async def list_usage_case_audit_log(
    code: str,
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    caller: Caller = Depends(usages_reader),
    use_case: ListUsageCaseAuditLogUseCase = Depends(get_usage_case_audit_log_use_case),
) -> AuditLogPageResponse:
    """The case's own journal, most recent first."""
    page = await use_case.execute(code, _reader(caller), limit, offset)
    return to_audit_log_page_response(page)


@router.post(
    "/{code}/keys",
    response_model=MintedApiKeyResponse,
    status_code=status.HTTP_201_CREATED,
    operation_id="mintUsageCaseKey",
)
async def mint_usage_case_key(
    code: str,
    payload: MintUsageCaseKeyRequest,
    manager: User = Depends(get_current_manager),
    use_case: MintUsageCaseKeyUseCase = Depends(get_mint_usage_case_key_use_case),
    session: AsyncSession = Depends(get_db),
) -> MintedApiKeyResponse:
    """Mints an automation's key, bound to this case. The token shows once."""
    assert manager.id is not None
    minted = await use_case.execute(
        MintUsageCaseKeyCommand(
            actor_id=manager.id,
            code=code,
            name=payload.name,
            target_name=payload.target_name,
            expires_on=payload.expires_on,
        )
    )
    await session.commit()
    return MintedApiKeyResponse(
        key=to_api_key_response(minted.key, minted.people, clock.now(), minted.cases),
        token=minted.token,
    )


@router.get(
    "/{code}/keys",
    response_model=list[ApiKeyResponse],
    operation_id="listUsageCaseKeys",
)
async def list_usage_case_keys(
    code: str,
    manager: User = Depends(get_current_manager),
    use_case: ListUsageCaseKeysUseCase = Depends(get_list_usage_case_keys_use_case),
) -> list[ApiKeyResponse]:
    """The keys bound to this case, revoked ones included. Revoke through `/api-keys`."""
    assert manager.id is not None
    listing = await use_case.execute(manager.id, code)
    now = clock.now()
    return [
        to_api_key_response(key, listing.people, now, listing.cases)
        for key in listing.keys
    ]
