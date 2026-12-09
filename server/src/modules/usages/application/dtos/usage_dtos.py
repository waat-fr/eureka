"""What the use cases of the module take and hand back."""

from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import date
from typing import Any

from src.modules.usages.domain.entities.usage_case import (
    Level,
    Pole,
    UsageCase,
    UsageKind,
    UsageStatus,
    UsageTarget,
)
from src.modules.usages.domain.entities.usage_execution import ExecutionSource
from src.modules.users.domain.entities.user import User


@dataclass(frozen=True)
class Reader:
    """Who reads: a person, read by their role, or a machine, read by its scope.

    A key never inherits its owner's role: `usages:read` reads every case, as
    `users:read` reads the whole directory.
    """

    user_id: int
    is_machine: bool = False


@dataclass(frozen=True)
class UsageCaseView:
    """A case, and what a screen reads beside it."""

    case: UsageCase
    #: Everyone the case names — champion, author, the people in its history.
    people: Mapping[int, User]
    possible_duplicate_of: str | None
    merged_into: str | None
    #: Runs by month, « 2027-03 » → 42.
    executions_by_month: dict[str, int]
    #: Hours spent by month, « 2027-03 » → 6.5.
    time_spent_by_month: dict[str, float]
    #: This month's runs, target by target, as the gain counts them.
    counters: dict[str, int] = field(default_factory=dict)
    #: The latest day the case ran on, if it ever did.
    last_execution_on: date | None = None

    @property
    def time_spent_hours(self) -> float:
        return sum(self.time_spent_by_month.values())

    def person(self, user_id: int | None) -> User | None:
        return None if user_id is None else self.people.get(user_id)


@dataclass(frozen=True)
class FileUsageCaseCommand:
    actor_id: int
    kind: UsageKind
    pole: Pole
    entry: dict[str, Any]
    champion_id: int | None = None
    name: str | None = None


#: The fields a manager may change on a case, by name.
EDITABLE_FIELDS = (
    "name",
    "owner",
    "pole",
    "level",
    "champion_id",
    "entry",
    "qualification",
    "checkpoint",
    "test",
    "next_review",
    "possible_duplicate_of",
)


@dataclass(frozen=True)
class UsageCasePatch:
    """What a manager changes on a case. Only the fields in `given` move.

    `possible_duplicate_of` is a code, as the screen names a case.
    """

    given: frozenset[str]
    name: str | None = None
    owner: str | None = None
    pole: Pole | None = None
    level: Level | None = None
    champion_id: int | None = None
    entry: dict[str, Any] | None = None
    qualification: dict[str, Any] | None = None
    checkpoint: dict[str, Any] | None = None
    test: dict[str, Any] | None = None
    next_review: date | None = None
    possible_duplicate_of: str | None = None


@dataclass(frozen=True)
class ChangeUsageStatusCommand:
    actor_id: int
    code: str
    status: UsageStatus
    reason: str
    merged_into: str | None = None


@dataclass(frozen=True)
class DeclareUsageTimeCommand:
    actor_id: int
    code: str
    month: date
    hours: float
    note: str | None = None


@dataclass(frozen=True)
class UsageTimeLine:
    """One person's month on a case."""

    user: User | None
    user_id: int
    month: date
    hours: float
    note: str | None


@dataclass(frozen=True)
class RecordUsageExecutionCommand:
    actor_id: int
    code: str
    source: ExecutionSource
    count: int = 1
    occurred_on: date | None = None
    target_name: str | None = None
    api_key_id: int | None = None
    #: The use case the calling key is bound to, if it is: it writes nowhere else.
    key_case_id: int | None = None
    #: The target the calling key is bound to, if it names one.
    key_target_name: str | None = None


@dataclass(frozen=True)
class MintUsageCaseKeyCommand:
    """An automation's own key, bound to one case and maybe one of its targets."""

    actor_id: int
    code: str
    name: str
    target_name: str | None = None
    expires_on: date | None = None


@dataclass(frozen=True)
class RecordedExecution:
    code: str
    occurred_on: date
    count: int
    target_name: str | None
    source: ExecutionSource
    #: Runs the case has logged in that month, this one included.
    month_total: int


@dataclass(frozen=True)
class CaseGain:
    code: str
    name: str
    hours: float
    measured: bool


@dataclass(frozen=True)
class UsageFigures:
    """The COMEX figures of one month: what was given back, and where."""

    month: date
    hours_given_back: float
    gains: list[CaseGain]
    deployed_by_pole: dict[Pole, int]
    in_test: list[UsageCase] = field(default_factory=list)


@dataclass(frozen=True)
class TargetsReplacement:
    actor_id: int
    code: str
    targets: list[UsageTarget]
