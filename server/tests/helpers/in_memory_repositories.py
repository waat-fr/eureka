"""In-memory repositories, to test use cases without a database or mocks.

They implement the same ports as the infrastructure: a use case that passes
here passes in production, persistence aside.
"""

import copy
from collections import defaultdict
from collections.abc import Collection
from datetime import date, datetime

from src.modules.api_keys.domain.entities.api_key import ApiKey
from src.modules.api_keys.domain.repositories.api_key_repository import ApiKeyRepository
from src.modules.audit_logs.domain.entities.audit_log import AuditLog, AuditLogFilter
from src.modules.audit_logs.domain.repositories.audit_log_repository import (
    AuditLogRepository,
)
from src.modules.automation_shares.domain.entities.automation_share import (
    AutomationShare,
)
from src.modules.automation_shares.domain.repositories.automation_share_repository import (
    AutomationShareRepository,
)
from src.modules.usages.domain.entities.usage_case import UsageCase
from src.modules.usages.domain.entities.usage_execution import (
    ExecutionTally,
    UsageExecution,
)
from src.modules.usages.domain.entities.usage_time_entry import UsageTimeEntry
from src.modules.usages.domain.repositories.usage_repositories import (
    UsageCaseRepository,
    UsageExecutionRepository,
    UsageTimeRepository,
)
from src.modules.users.domain.entities.user import User
from src.modules.users.domain.repositories.user_repository import UserRepository


class InMemoryUserRepository(UserRepository):
    def __init__(self, users: list[User] | None = None) -> None:
        self._users: dict[int, User] = {}
        self._next_id = 1
        #: How many writes it took: the freshness window of the last login can
        #: only be checked by counting what the use case persists.
        self.updates = 0
        for user in users or []:
            self._users[user.id or self._next_id] = user
            self._next_id = max(self._next_id, (user.id or 0) + 1)

    async def get_by_id(self, user_id: int) -> User | None:
        return self._users.get(user_id)

    async def get_by_entra_oid(self, entra_oid: str) -> User | None:
        return next((u for u in self._users.values() if u.entra_oid == entra_oid), None)

    async def get_by_email(self, email: str) -> User | None:
        target = email.strip().lower()
        return next((u for u in self._users.values() if u.email == target), None)

    async def list_all(self, include_inactive: bool = False) -> list[User]:
        return [u for u in self._users.values() if include_inactive or u.is_active]

    async def add(self, user: User) -> User:
        user.id = self._next_id
        self._next_id += 1
        self._users[user.id] = user
        return user

    async def update(self, user: User) -> User:
        self.updates += 1
        if user.id is not None:
            self._users[user.id] = user
        return user


class InMemoryApiKeyRepository(ApiKeyRepository):
    def __init__(self, keys: list[ApiKey] | None = None) -> None:
        self._keys: dict[int, ApiKey] = {}
        self._next_id = 1
        for key in keys or []:
            self._keys[key.id or self._next_id] = key
            self._next_id = max(self._next_id, (key.id or 0) + 1)

    async def add(self, key: ApiKey) -> ApiKey:
        key.id = self._next_id
        self._next_id += 1
        self._keys[key.id] = key
        return key

    async def get_by_id(self, key_id: int) -> ApiKey | None:
        return self._keys.get(key_id)

    async def get_by_public_id(self, public_id: str) -> ApiKey | None:
        return next((k for k in self._keys.values() if k.public_id == public_id), None)

    async def list_all(self) -> list[ApiKey]:
        return sorted(self._keys.values(), key=lambda k: k.created_at, reverse=True)

    async def list_for_usage_case(self, usage_case_id: int) -> list[ApiKey]:
        return [k for k in await self.list_all() if k.usage_case_id == usage_case_id]

    async def update(self, key: ApiKey) -> None:
        if key.id is not None:
            self._keys[key.id] = key

    async def record_use(self, key_id: int, used_at: datetime) -> None:
        key = self._keys.get(key_id)
        if key is not None:
            key.last_used_at = used_at


class InMemoryAuditLogRepository(AuditLogRepository):
    def __init__(self) -> None:
        self.logs: list[AuditLog] = []

    async def add(self, log: AuditLog) -> AuditLog:
        log.id = len(self.logs) + 1
        self.logs.append(log)
        return log

    def _for_user(self, user_id: int) -> list[AuditLog]:
        return sorted(
            (
                log
                for log in self.logs
                if log.actor_id == user_id or log.target_user_id == user_id
            ),
            key=lambda log: (log.at, log.id or 0),
            reverse=True,
        )

    async def list_for_user(
        self, user_id: int, limit: int, offset: int
    ) -> list[AuditLog]:
        return self._for_user(user_id)[offset : offset + limit]

    async def count_for_user(self, user_id: int) -> int:
        return len(self._for_user(user_id))

    def _for_usage_case(self, usage_case_id: int) -> list[AuditLog]:
        return sorted(
            (log for log in self.logs if log.usage_case_id == usage_case_id),
            key=lambda log: (log.at, log.id or 0),
            reverse=True,
        )

    async def list_for_usage_case(
        self, usage_case_id: int, limit: int, offset: int
    ) -> list[AuditLog]:
        return self._for_usage_case(usage_case_id)[offset : offset + limit]

    async def count_for_usage_case(self, usage_case_id: int) -> int:
        return len(self._for_usage_case(usage_case_id))

    def _all(self, kept: AuditLogFilter | None) -> list[AuditLog]:
        # The criteria are answered by the filter itself rather than rewritten
        # here: this register and the real one must not be able to disagree
        # about what a reader asked for.
        return sorted(
            (log for log in self.logs if kept is None or kept.holds(log)),
            key=lambda log: (log.at, log.id or 0),
            reverse=True,
        )

    async def list_all(
        self, limit: int, offset: int, kept: AuditLogFilter | None = None
    ) -> list[AuditLog]:
        return self._all(kept)[offset : offset + limit]

    async def count_all(self, kept: AuditLogFilter | None = None) -> int:
        return len(self._all(kept))


class InMemoryUsageCaseRepository(UsageCaseRepository):
    """Cases held as written: a copy goes in and a copy comes out, as a row would."""

    def __init__(self, cases: list[UsageCase] | None = None) -> None:
        self._cases: dict[int, UsageCase] = {}
        self._next_id = 1
        self._next_line = 1
        for case in cases or []:
            self._store(case)

    def _store(self, case: UsageCase) -> None:
        if case.id is None:
            case.id = self._next_id
        self._next_id = max(self._next_id, case.id + 1)
        for line in case.history:
            if line.id is None:
                line.id = self._next_line
                self._next_line += 1
        self._cases[case.id] = copy.deepcopy(case)

    async def add(self, case: UsageCase) -> UsageCase:
        case.id = None
        self._store(case)
        return case

    async def update(self, case: UsageCase) -> UsageCase:
        self._store(case)
        return case

    async def get_by_code(self, code: str) -> UsageCase | None:
        found = next(
            (c for c in self._cases.values() if c.code == code.strip().upper()), None
        )
        return copy.deepcopy(found)

    async def get_by_id(self, case_id: int) -> UsageCase | None:
        return copy.deepcopy(self._cases.get(case_id))

    def _sorted(self, cases: list[UsageCase]) -> list[UsageCase]:
        return [
            copy.deepcopy(c)
            for c in sorted(
                cases, key=lambda c: (c.created_at, c.id or 0), reverse=True
            )
        ]

    async def list_all(self) -> list[UsageCase]:
        return self._sorted(list(self._cases.values()))

    async def list_for_member(self, user_id: int) -> list[UsageCase]:
        return self._sorted(
            [
                c
                for c in self._cases.values()
                if user_id in (c.champion_id, c.created_by_id)
            ]
        )

    async def last_sequence(self, year: int) -> int:
        prefix = f"CU-{year}-"
        return max(
            (
                int(c.code.removeprefix(prefix))
                for c in self._cases.values()
                if c.code.startswith(prefix)
            ),
            default=0,
        )


class InMemoryUsageExecutionRepository(UsageExecutionRepository):
    def __init__(self) -> None:
        self.executions: list[UsageExecution] = []

    async def add(self, execution: UsageExecution) -> UsageExecution:
        execution.id = len(self.executions) + 1
        self.executions.append(execution)
        return execution

    async def tally(self, case_ids: Collection[int] | None) -> list[ExecutionTally]:
        totals: dict[tuple[int, str | None, date], int] = defaultdict(int)
        for run in self.executions:
            if case_ids is None or run.case_id in case_ids:
                month = run.occurred_on.replace(day=1)
                totals[(run.case_id, run.target_name, month)] += run.count
        return [
            ExecutionTally(case_id=c, target_name=t, month=m, count=n)
            for (c, t, m), n in totals.items()
        ]

    async def last_runs(self, case_ids: Collection[int]) -> dict[int, date]:
        last: dict[int, date] = {}
        for run in self.executions:
            if run.case_id in case_ids:
                last[run.case_id] = max(
                    last.get(run.case_id, run.occurred_on), run.occurred_on
                )
        return last


class InMemoryUsageTimeRepository(UsageTimeRepository):
    def __init__(self) -> None:
        self.entries: dict[tuple[int, int, date], UsageTimeEntry] = {}

    async def upsert(self, entry: UsageTimeEntry) -> UsageTimeEntry:
        key = (entry.case_id, entry.user_id, entry.month)
        entry.id = (
            self.entries[key].id if key in self.entries else len(self.entries) + 1
        )
        self.entries[key] = entry
        return entry

    async def get(
        self, case_id: int, user_id: int, month: date
    ) -> UsageTimeEntry | None:
        return self.entries.get((case_id, user_id, month))

    async def list_for_cases(
        self, case_ids: Collection[int] | None
    ) -> list[UsageTimeEntry]:
        return sorted(
            (
                e
                for e in self.entries.values()
                if case_ids is None or e.case_id in case_ids
            ),
            key=lambda e: (e.month, e.id or 0),
        )


class InMemoryAutomationShareRepository(AutomationShareRepository):
    def __init__(self) -> None:
        self.shares: dict[tuple[int, date], AutomationShare] = {}

    async def get(self, user_id: int, month: date) -> AutomationShare | None:
        return self.shares.get((user_id, month))

    async def upsert(self, share: AutomationShare) -> AutomationShare:
        key = (share.user_id, share.month)
        share.id = self.shares[key].id if key in self.shares else len(self.shares) + 1
        self.shares[key] = share
        return share

    async def list_for_month(self, month: date) -> list[AutomationShare]:
        return sorted(
            (s for (_, m), s in self.shares.items() if m == month),
            key=lambda s: s.answered_at,
        )
