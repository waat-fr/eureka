"""Time spent building, testing and maintaining a case.

What a case cost, beside what it gives back: one figure per person and per
month, declared again to be corrected rather than added to.
"""

from dataclasses import dataclass, field
from datetime import date, datetime

from src.shared.exceptions.domain_exceptions import ValidationError
from src.shared.utils import clock

#: Time is declared by the quarter of an hour.
HOURS_STEP = 0.25


@dataclass
class UsageTimeEntry:
    """The hours one person spent on one case in one month."""

    id: int | None
    case_id: int
    user_id: int
    #: The first day of the month.
    month: date
    hours: float
    note: str | None = None
    declared_at: datetime = field(default_factory=clock.now)

    def __post_init__(self) -> None:
        if self.hours < 0:
            raise ValidationError("Time spent is never negative.")
        if (self.hours / HOURS_STEP) % 1:
            raise ValidationError("Time is declared by the quarter of an hour.")
        if self.month.day != 1:
            self.month = self.month.replace(day=1)
        self.note = (self.note or "").strip() or None
