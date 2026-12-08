"""Port for the monthly answers."""

from abc import ABC, abstractmethod
from datetime import date

from src.modules.automation_shares.domain.entities.automation_share import (
    AutomationShare,
)


class AutomationShareRepository(ABC):
    @abstractmethod
    async def get(self, user_id: int, month: date) -> AutomationShare | None: ...

    @abstractmethod
    async def upsert(self, share: AutomationShare) -> AutomationShare:
        """One answer per person and month: answering again replaces it."""
        ...

    @abstractmethod
    async def list_for_month(self, month: date) -> list[AutomationShare]: ...
