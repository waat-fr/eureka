"""The execution log: what a skill or an automation reports having run.

It is what turns an estimated gain into a measured one. A line is cheap and
there are many of them, so it is never audited: the log is its own trace.
"""

from dataclasses import dataclass, field
from datetime import date, datetime
from enum import StrEnum

from src.shared.exceptions.domain_exceptions import (
    ForbiddenActionError,
    ValidationError,
)
from src.shared.utils import clock


class KeyBoundElsewhereError(ForbiddenActionError):
    """A key bound to one use case was used to log runs of another."""


class KeyBoundToTargetError(ForbiddenActionError):
    """A key bound to one target was used to log runs of another."""


class ExecutionSource(StrEnum):
    """Who reported the runs: a machine with its key, or a person by hand."""

    API_KEY = "api_key"
    HUMAN = "human"


@dataclass
class UsageExecution:
    """`count` runs of a case on one day, possibly for one of its targets."""

    id: int | None
    case_id: int
    occurred_on: date
    count: int
    source: ExecutionSource
    recorded_by_id: int
    target_name: str | None = None
    api_key_id: int | None = None
    recorded_at: datetime = field(default_factory=clock.now)

    def __post_init__(self) -> None:
        if self.count < 1:
            raise ValidationError("An execution counts at least one run.")
        self.target_name = (self.target_name or "").strip() or None
        if self.source is ExecutionSource.API_KEY and self.api_key_id is None:
            raise ValidationError("Runs reported by a key name the key.")


@dataclass(frozen=True)
class ExecutionTally:
    """How many runs a case logged in a month, for a target or for none."""

    case_id: int
    target_name: str | None
    month: date
    count: int
