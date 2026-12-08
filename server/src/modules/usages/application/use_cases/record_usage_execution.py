"""A skill or an automation reports having run.

Open to machines, whose key names whoever answers for them, and to managers
by hand. A champion does not log runs by hand: a count typed in is a
declaration, and the gain already weighs those at half.

Never audited: there are many of them, and the log is its own trace.
"""

from src.modules.usages.application.dtos.usage_dtos import (
    RecordedExecution,
    RecordUsageExecutionCommand,
)
from src.modules.usages.application.services.case_access import found, manager
from src.modules.usages.domain.entities.usage_execution import (
    ExecutionSource,
    KeyBoundElsewhereError,
    KeyBoundToTargetError,
    UsageExecution,
)
from src.modules.usages.domain.repositories.usage_repositories import (
    UsageCaseRepository,
    UsageExecutionRepository,
)
from src.modules.users.domain.repositories.user_repository import UserRepository
from src.shared.exceptions.domain_exceptions import ForbiddenActionError
from src.shared.utils import clock
from src.shared.utils.months import first_day


class RecordUsageExecutionUseCase:
    def __init__(
        self,
        cases: UsageCaseRepository,
        executions: UsageExecutionRepository,
        users: UserRepository,
    ) -> None:
        self._cases = cases
        self._executions = executions
        self._users = users

    async def execute(self, command: RecordUsageExecutionCommand) -> RecordedExecution:
        if command.source is ExecutionSource.HUMAN:
            await manager(self._users, command.actor_id)
        else:
            owner = await self._users.get_by_id(command.actor_id)
            if owner is None or not owner.can_write():
                raise ForbiddenActionError("The owner of this key may not write.")

        case = await found(self._cases, command.code)
        assert case.id is not None
        if command.key_case_id is not None and command.key_case_id != case.id:
            raise KeyBoundElsewhereError(
                f"This key is bound to another use case than {case.code}."
            )
        target_name = _target_for(command)
        if target_name is not None:
            target_name = case.target_named(target_name)

        execution = UsageExecution(
            id=None,
            case_id=case.id,
            occurred_on=command.occurred_on or clock.today(),
            count=command.count,
            source=command.source,
            recorded_by_id=command.actor_id,
            target_name=target_name,
            api_key_id=command.api_key_id,
        )
        await self._executions.add(execution)

        month = first_day(execution.occurred_on)
        total = sum(
            tally.count
            for tally in await self._executions.tally([case.id])
            if tally.month == month
        )
        return RecordedExecution(
            code=case.code,
            occurred_on=execution.occurred_on,
            count=execution.count,
            target_name=execution.target_name,
            source=execution.source,
            month_total=total,
        )


def _target_for(command: RecordUsageExecutionCommand) -> str | None:
    """The target the runs are for: the one asked, or the one the key serves.

    A key bound to a target reports for it when the call names none, and is
    refused when the call names another: a script cannot speak for a team its
    key was not handed for.
    """
    asked = (command.target_name or "").strip() or None
    bound = command.key_target_name
    if bound is None:
        return asked
    if asked is not None and asked.casefold() != bound.casefold():
        raise KeyBoundToTargetError(
            f"This key reports runs for the target « {bound} » only."
        )
    return bound
