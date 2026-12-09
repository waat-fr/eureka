"""Port for naming a use case wherever another module mentions one.

In `shared` because two modules read it — the audit log names the case a line
is about, the table of keys the case a key is bound to — and neither owns the
other. The usages module implements it.
"""

from abc import ABC, abstractmethod
from collections.abc import Collection
from dataclasses import dataclass


@dataclass(frozen=True)
class UsageCaseLabel:
    """How a reader names a use case: its code, and its name."""

    code: str
    name: str


class UsageCaseLabels(ABC):
    """Reads the code and name of the use cases a page of the log names."""

    @abstractmethod
    async def labels(self, case_ids: Collection[int]) -> dict[int, UsageCaseLabel]:
        """The cases found among these ids. One deleted since is simply absent."""
        ...
