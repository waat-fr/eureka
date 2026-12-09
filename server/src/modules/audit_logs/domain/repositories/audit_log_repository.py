"""Port for the audit log."""

from abc import ABC, abstractmethod

from src.modules.audit_logs.domain.entities.audit_log import AuditLog, AuditLogFilter


class AuditLogRepository(ABC):
    """Persistence contract for the audit log."""

    @abstractmethod
    async def add(self, log: AuditLog) -> AuditLog: ...

    @abstractmethod
    async def list_for_user(
        self, user_id: int, limit: int, offset: int
    ) -> list[AuditLog]:
        """Everything one person's id appears on, most recent first.

        Both sides of it: what they did, and what was done to them. A log that
        only held their own gestures would leave out the day their role was
        changed — one of the things one opens a colleague's panel to find out.
        """
        ...

    @abstractmethod
    async def count_for_user(self, user_id: int) -> int: ...

    @abstractmethod
    async def list_for_usage_case(
        self, usage_case_id: int, limit: int, offset: int
    ) -> list[AuditLog]:
        """One use case's journal, most recent first."""
        ...

    @abstractmethod
    async def count_for_usage_case(self, usage_case_id: int) -> int: ...

    @abstractmethod
    async def list_all(
        self, limit: int, offset: int, kept: AuditLogFilter | None = None
    ) -> list[AuditLog]:
        """The whole register, most recent first, narrowed to what was asked.

        The filter is one object rather than a criterion per argument: they are
        answered together, and a reader adding a fourth must not have to widen
        every signature that carries them.
        """
        ...

    @abstractmethod
    async def count_all(self, kept: AuditLogFilter | None = None) -> int:
        """How long the register is once narrowed — not how long a page is."""
        ...
