"""The super champion qualifies a case: names it, levels it, fills its sheets."""

from datetime import date
from typing import Any

from src.modules.audit_logs.domain.entities.audit_log import AuditAction, AuditLog
from src.modules.audit_logs.domain.repositories.audit_log_repository import (
    AuditLogRepository,
)
from src.modules.usages.application.dtos.usage_dtos import (
    EDITABLE_FIELDS,
    UsageCasePatch,
    UsageCaseView,
)
from src.modules.usages.application.services.case_access import (
    CaseViews,
    found,
    manager,
)
from src.modules.usages.domain.entities.usage_case import UsageCase
from src.modules.usages.domain.repositories.usage_repositories import (
    UsageCaseRepository,
)
from src.modules.users.domain.repositories.user_repository import UserRepository
from src.shared.exceptions.domain_exceptions import ValidationError
from src.shared.utils import clock

#: The sheets: a line says they moved, never what they held.
SHEETS = ("entry", "qualification", "checkpoint", "test")


class UpdateUsageCaseUseCase:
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

    async def execute(
        self, actor_id: int, code: str, patch: UsageCasePatch
    ) -> UsageCaseView:
        await manager(self._users, actor_id)
        case = await found(self._cases, code)

        moved: list[tuple[str, str | None, str | None]] = []
        for name in EDITABLE_FIELDS:
            if name not in patch.given:
                continue
            before = await self._said(case, name)
            await self._apply(case, name, patch)
            after = await self._said(case, name)
            if before != after:
                shown = name not in SHEETS
                moved.append(
                    (name, before if shown else None, after if shown else None)
                )
        case.__post_init__()
        await self._cases.update(case)

        now = clock.now()
        for name, before, after in moved:
            await self._audit_logs.add(
                AuditLog(
                    action=AuditAction.USAGE_UPDATE,
                    actor_id=actor_id,
                    at=now,
                    old_value=before,
                    new_value=after,
                    payload={"field": name, "code": case.code},
                    usage_case_id=case.id,
                )
            )
        return await self._views.one(case)

    async def _apply(self, case: UsageCase, name: str, patch: UsageCasePatch) -> None:
        if name == "possible_duplicate_of":
            case.possible_duplicate_of_id = await self._duplicate(case, patch)
        elif name == "champion_id":
            if patch.champion_id is not None:
                named = await self._users.get_by_id(patch.champion_id)
                if named is None or not named.can_write():
                    raise ValidationError("The champion named is not a member.")
            case.champion_id = patch.champion_id
        elif name in SHEETS:
            setattr(case, name, dict(getattr(patch, name) or {}))
        elif name == "pole":
            if patch.pole is None:
                raise ValidationError("A case always belongs to a pole.")
            case.pole = patch.pole
        elif name in ("name", "owner"):
            setattr(case, name, getattr(patch, name) or "")
        else:
            setattr(case, name, getattr(patch, name))

    async def _duplicate(self, case: UsageCase, patch: UsageCasePatch) -> int | None:
        if patch.possible_duplicate_of is None:
            return None
        other = await found(self._cases, patch.possible_duplicate_of)
        if other.id == case.id:
            raise ValidationError("A case is no duplicate of itself.")
        return other.id

    async def _said(self, case: UsageCase, name: str) -> str | None:
        """A field as the journal writes it."""
        if name == "possible_duplicate_of":
            if case.possible_duplicate_of_id is None:
                return None
            other = await self._cases.get_by_id(case.possible_duplicate_of_id)
            return None if other is None else other.code
        value: Any = getattr(case, name)
        if value is None:
            return None
        if isinstance(value, date):
            return value.isoformat()
        if isinstance(value, dict):
            return repr(sorted(value.items()))
        return str(value)
