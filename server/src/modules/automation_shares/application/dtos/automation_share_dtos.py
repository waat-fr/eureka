"""What the monthly question hands back."""

from dataclasses import dataclass
from datetime import date, datetime

from src.modules.automation_shares.domain.entities.automation_share import (
    AutomationShare,
)
from src.modules.users.domain.entities.user import User


@dataclass(frozen=True)
class MyAutomationShare:
    """The month asked about, and what one said of it, if anything."""

    month: date
    share: int | None
    answered_at: datetime | None
    #: Only a champion is asked.
    asked: bool


@dataclass(frozen=True)
class AnswerAutomationShareCommand:
    actor_id: int
    month: date
    share: int


@dataclass(frozen=True)
class SignedShare:
    user: User | None
    share: AutomationShare


@dataclass(frozen=True)
class AutomationShareReport:
    """A month's answers, read by the super champion."""

    month: date
    champions: int
    answers: list[SignedShare]

    @property
    def answered(self) -> int:
        return len(self.answers)

    @property
    def average(self) -> float | None:
        if not self.answers:
            return None
        return sum(a.share.share for a in self.answers) / len(self.answers)
