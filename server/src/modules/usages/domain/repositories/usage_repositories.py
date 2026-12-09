"""Ports of the use cases module."""

from abc import ABC, abstractmethod
from collections.abc import Collection
from datetime import date

from src.modules.usages.domain.entities.usage_case import UsageCase
from src.modules.usages.domain.entities.usage_execution import (
    ExecutionTally,
    UsageExecution,
)
from src.modules.usages.domain.entities.usage_time_entry import UsageTimeEntry


class UsageCaseRepository(ABC):
    """A case is read and written whole: its targets and its history with it."""

    @abstractmethod
    async def add(self, case: UsageCase) -> UsageCase: ...

    @abstractmethod
    async def update(self, case: UsageCase) -> UsageCase:
        """Writes the case, replaces its targets, and appends new history lines."""
        ...

    @abstractmethod
    async def get_by_code(self, code: str) -> UsageCase | None: ...

    @abstractmethod
    async def get_by_id(self, case_id: int) -> UsageCase | None: ...

    @abstractmethod
    async def list_all(self) -> list[UsageCase]:
        """Every case, most recent first."""
        ...

    @abstractmethod
    async def list_for_member(self, user_id: int) -> list[UsageCase]:
        """The cases a champion holds or filed, most recent first."""
        ...

    @abstractmethod
    async def last_sequence(self, year: int) -> int:
        """The highest rank a code of that year has been given, 0 if none.

        Read off the codes themselves, which are never deleted: a rank once
        handed out is never handed out again.
        """
        ...


class UsageExecutionRepository(ABC):
    @abstractmethod
    async def add(self, execution: UsageExecution) -> UsageExecution: ...

    @abstractmethod
    async def tally(self, case_ids: Collection[int] | None) -> list[ExecutionTally]:
        """Runs summed by case, target and month. `None` reads every case."""
        ...

    @abstractmethod
    async def last_runs(self, case_ids: Collection[int]) -> dict[int, date]:
        """The latest day each case ran on. A case that never ran is absent."""
        ...


class UsageTimeRepository(ABC):
    @abstractmethod
    async def upsert(self, entry: UsageTimeEntry) -> UsageTimeEntry:
        """Declares a person's month on a case, replacing what was declared."""
        ...

    @abstractmethod
    async def get(
        self, case_id: int, user_id: int, month: date
    ) -> UsageTimeEntry | None: ...

    @abstractmethod
    async def list_for_cases(
        self, case_ids: Collection[int] | None
    ) -> list[UsageTimeEntry]:
        """Every declaration on these cases, oldest month first."""
        ...
