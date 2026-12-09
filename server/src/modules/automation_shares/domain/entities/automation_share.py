"""The monthly question to the champions: how much of your time went to automation?

Asked of the champions alone, once a month, and answered with one of five
shares. Not anonymous: the super champion reads it to know who has room to
take on a case, and who is already spent.
"""

from dataclasses import dataclass, field
from datetime import date, datetime

from src.shared.exceptions.domain_exceptions import ValidationError
from src.shared.utils import clock
from src.shared.utils.months import first_day, previous_month

#: The answers offered, in percent of the month.
SHARES = (0, 10, 20, 30, 40)


def answerable_months(today: date) -> tuple[date, date]:
    """The current month, and the one before for whoever answers late."""
    current = first_day(today)
    return current, previous_month(current)


@dataclass
class AutomationShare:
    """What one champion said of one month."""

    id: int | None
    user_id: int
    #: The first day of the month.
    month: date
    share: int
    answered_at: datetime = field(default_factory=clock.now)

    def __post_init__(self) -> None:
        if self.share not in SHARES:
            raise ValidationError(
                f"A share is one of {', '.join(str(s) for s in SHARES)}."
            )
        self.month = first_day(self.month)
