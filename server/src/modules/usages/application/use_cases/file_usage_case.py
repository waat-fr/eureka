"""A champion hands in an entry sheet.

A champion files for themselves and nobody else: whatever the sheet says, they
are its champion. A manager may file for a champion, and is the champion of
what they file for nobody.
"""

from src.modules.audit_logs.domain.entities.audit_log import AuditAction, AuditLog
from src.modules.audit_logs.domain.repositories.audit_log_repository import (
    AuditLogRepository,
)
from src.modules.usages.application.dtos.usage_dtos import (
    FileUsageCaseCommand,
    UsageCaseView,
)
from src.modules.usages.application.services.case_access import CaseViews
from src.modules.usages.domain.entities.usage_case import UsageCase, case_code
from src.modules.usages.domain.repositories.usage_repositories import (
    UsageCaseRepository,
)
from src.modules.users.domain.repositories.user_repository import UserRepository
from src.shared.exceptions.domain_exceptions import (
    ForbiddenActionError,
    ValidationError,
)
from src.shared.utils import clock


class FileUsageCaseUseCase:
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

    async def execute(self, command: FileUsageCaseCommand) -> UsageCaseView:
        actor = await self._users.get_by_id(command.actor_id)
        if actor is None or not actor.can_write():
            raise ForbiddenActionError("This account may not file a use case.")

        champion = actor
        if actor.is_manager and command.champion_id not in (None, actor.id):
            assert command.champion_id is not None
            named = await self._users.get_by_id(command.champion_id)
            if named is None or not named.can_write():
                raise ValidationError("The champion named is not a member.")
            champion = named

        now = clock.now()
        year = clock.today().year
        sequence = await self._cases.last_sequence(year) + 1
        case = UsageCase.file(
            code=case_code(year, sequence),
            kind=command.kind,
            pole=command.pole,
            entry=command.entry,
            champion_id=champion.id,
            created_by_id=command.actor_id,
            owner=champion.label,
            name=command.name,
            at=now,
        )
        await self._cases.add(case)
        await self._audit_logs.add(
            AuditLog(
                action=AuditAction.USAGE_CREATE,
                actor_id=command.actor_id,
                at=now,
                target_user_id=champion.id,
                new_value=case.code,
                usage_case_id=case.id,
            )
        )
        return await self._views.one(case)
