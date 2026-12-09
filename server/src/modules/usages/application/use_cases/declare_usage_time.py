"""Time spent on a case, declared month by month by whoever spent it.

A manager declares on any case; a champion on theirs. Each declares their own
time and nobody else's.
"""

from src.modules.audit_logs.domain.entities.audit_log import AuditAction, AuditLog
from src.modules.audit_logs.domain.repositories.audit_log_repository import (
    AuditLogRepository,
)
from src.modules.usages.application.dtos.usage_dtos import (
    DeclareUsageTimeCommand,
    Reader,
    UsageTimeLine,
)
from src.modules.usages.application.services.case_access import visible
from src.modules.usages.domain.entities.usage_time_entry import UsageTimeEntry
from src.modules.usages.domain.repositories.usage_repositories import (
    UsageCaseRepository,
    UsageTimeRepository,
)
from src.modules.users.domain.repositories.user_repository import UserRepository
from src.shared.exceptions.domain_exceptions import ForbiddenActionError
from src.shared.utils import clock
from src.shared.utils.months import month_key


class DeclareUsageTimeUseCase:
    def __init__(
        self,
        cases: UsageCaseRepository,
        times: UsageTimeRepository,
        users: UserRepository,
        audit_logs: AuditLogRepository,
    ) -> None:
        self._cases = cases
        self._times = times
        self._users = users
        self._audit_logs = audit_logs

    async def execute(self, command: DeclareUsageTimeCommand) -> UsageTimeLine:
        actor = await self._users.get_by_id(command.actor_id)
        if actor is None or not actor.can_write():
            raise ForbiddenActionError("This account may not declare time.")
        case = await visible(
            self._cases, self._users, command.code, Reader(command.actor_id)
        )
        assert case.id is not None

        now = clock.now()
        entry = UsageTimeEntry(
            id=None,
            case_id=case.id,
            user_id=command.actor_id,
            month=command.month,
            hours=command.hours,
            note=command.note,
            declared_at=now,
        )
        previous = await self._times.get(case.id, command.actor_id, entry.month)
        await self._times.upsert(entry)
        await self._audit_logs.add(
            AuditLog(
                action=AuditAction.USAGE_TIME_DECLARE,
                actor_id=command.actor_id,
                at=now,
                old_value=None if previous is None else f"{previous.hours:g}",
                new_value=f"{entry.hours:g}",
                payload={"code": case.code, "field": month_key(entry.month)},
                usage_case_id=case.id,
            )
        )
        return UsageTimeLine(
            user=actor,
            user_id=command.actor_id,
            month=entry.month,
            hours=entry.hours,
            note=entry.note,
        )
