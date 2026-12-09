"""Schemas of the use cases module.

The names are the client's `model.ts`, in snake case. The four sheets are
stored whole, as documents; they are typed here so the generated client reads
them field by field, and so a sheet stored before a field existed comes back
with that field at its default.
"""

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, Field

from src.modules.api_keys.domain.entities.api_key import NAME_MAX_LENGTH
from src.modules.usages.domain.entities.usage_case import (
    Confidence,
    Level,
    Period,
    Pole,
    UsageKind,
    UsageStatus,
)
from src.modules.usages.domain.entities.usage_execution import ExecutionSource
from src.shared.utils.months import MONTH_PATTERN

YesNo = Literal["yes", "no"]


class SecurityAnswers(BaseModel):
    """The six questions of the securing matrix, answered at the checkpoint."""

    destination: Literal["user", "internal", "system", "client"] | None = None
    review: Literal["always", "sample", "never"] | None = None
    correction: Literal["easy", "effort", "impossible"] | None = None
    volume: Literal["one", "tens", "hundreds"] | None = None
    data: Literal["green", "orange", "red"] | None = None
    commitment: Literal["none", "commitment", "person"] | None = None


class PresumedAnswers(BaseModel):
    """The three questions the qualification asks ahead of the checkpoint."""

    destination: Literal["user", "internal", "system", "client"] | None = None
    data: Literal["green", "orange", "red"] | None = None
    commitment: Literal["none", "commitment", "person"] | None = None


class EntrySheet(BaseModel):
    """The entry sheet a champion fills in. Two branches: a need, a case in place."""

    origin: str = ""
    description: str = Field(min_length=1)
    #: The three ranges are left unanswered (`None`) rather than guessed: a
    #: sheet brought up second-hand does not know them, and a zero would read
    #: as the first answer of each scale.
    frequency: float | None = Field(default=None, ge=0)
    duration: float | None = Field(default=None, ge=0)
    who: int | None = Field(default=None, ge=0)
    tools: list[str] = Field(default_factory=list)
    sensitive_data: Literal["yes", "no", "unknown"]
    today: str | None = None
    built_with: str | None = None
    users: int | None = None
    duration_with: float | None = None
    reusable: str | None = None


class Qualification(BaseModel):
    risk: YesNo | None = None
    presumed: PresumedAnswers = Field(default_factory=PresumedAnswers)
    exists: YesNo | None = None
    hours_at_stake: float | None = None
    effort: Literal["low", "medium", "high"] | None = None
    maturity: Literal["ready", "unclear", "not_ready"] | None = None
    quality_stake: bool = False
    level: Level | None = None
    need_decision: Literal["go", "waiting", "no", "merged"] | None = None
    in_place_decision: (
        Literal["adoption_only", "tracked", "tracked_and_shared"] | None
    ) = None
    reusable: str | None = None
    reason: str = ""


class Checkpoint(BaseModel):
    answers: SecurityAnswers = Field(default_factory=SecurityAnswers)
    override: Literal["A", "B", "C", "D"] | None = None
    override_reason: str = ""
    measures: list[int] = Field(default_factory=list)
    points: list[int] = Field(default_factory=list)
    measure_source: str = ""
    owner: str = ""
    notes: str = ""


class TestRun(BaseModel):
    start: date | None = None
    end: date | None = None
    business_criterion: str = ""
    criteria_met: list[int] = Field(default_factory=list)
    decision: Literal["keep", "recommend", "adjust", "abandon"] | None = None
    reason: str = ""
    adjusted: bool = False
    recommend_checks: list[int] = Field(default_factory=list)


class UsageTarget(BaseModel):
    """One team a case serves, and what it saves them."""

    name: str = Field(min_length=1, max_length=255)
    people: int = Field(ge=0)
    frequency: float = Field(ge=0)
    period: Period
    per_person: bool
    minutes_before: float = Field(ge=0)
    minutes_after: float = Field(ge=0)
    completion_rate: float = Field(ge=0, le=1)
    confidence: Confidence
    expected_frequency: float = Field(ge=0)
    expected_minutes_saved: float = Field(ge=0)


class UsageTargetResponse(UsageTarget):
    #: This month's runs, as the execution log counts them. Null when the log
    #: holds none: the gain then reads the estimate.
    counter: int | None


class UsagePerson(BaseModel):
    id: int
    display_name: str
    initials: str


class StatusHistoryLine(BaseModel):
    at: datetime
    status: UsageStatus
    by: UsagePerson | None
    reason: str


class UsageCaseResponse(BaseModel):
    id: int
    code: str
    name: str
    kind: UsageKind
    pole: Pole
    status: UsageStatus
    level: Level | None
    champion_id: int | None
    champion: UsagePerson | None
    owner: str
    created_by_id: int
    created_by: UsagePerson | None
    created_at: datetime
    entry: EntrySheet
    qualification: Qualification
    checkpoint: Checkpoint
    test: TestRun
    targets: list[UsageTargetResponse]
    next_review: date | None
    possible_duplicate_of: str | None
    merged_into: str | None
    interested: int
    history: list[StatusHistoryLine]
    #: Runs logged, by month: « 2027-03 » → 42. Months without a run are absent.
    executions_by_month: dict[str, int]
    #: The latest day the case ran on, as the execution log says. Null if never.
    last_execution_on: date | None
    time_spent_hours: float
    #: Hours spent, by month: « 2027-03 » → 6.5. Months without time are absent.
    time_spent_by_month: dict[str, float]


class CreateUsageCaseRequest(BaseModel):
    kind: UsageKind
    pole: Pole
    entry: EntrySheet
    #: Whom a manager files for. Ignored for a champion, who files for themselves.
    champion_id: int | None = None
    #: Drawn from the first sentence of the description when left out.
    name: str | None = Field(default=None, max_length=255)


class UpdateUsageCaseRequest(BaseModel):
    """Only the fields sent move. Null empties a field that may be empty."""

    name: str | None = Field(default=None, max_length=255)
    owner: str | None = Field(default=None, max_length=255)
    pole: Pole | None = None
    level: Level | None = None
    champion_id: int | None = None
    entry: EntrySheet | None = None
    qualification: Qualification | None = None
    checkpoint: Checkpoint | None = None
    test: TestRun | None = None
    next_review: date | None = None
    #: A code, « CU-2027-003 ».
    possible_duplicate_of: str | None = None


class ChangeUsageStatusRequest(BaseModel):
    status: UsageStatus
    reason: str = ""
    #: The code of the case a merge folds into. Required for « merged » only.
    merged_into: str | None = None


class DeclareUsageTimeRequest(BaseModel):
    month: str = Field(pattern=MONTH_PATTERN, examples=["2027-03"])
    hours: float = Field(ge=0, le=744, multiple_of=0.25)
    note: str | None = Field(default=None, max_length=2000)


class UsageTimeEntryResponse(BaseModel):
    user: UsagePerson | None
    month: str
    hours: float
    note: str | None


class RecordUsageExecutionRequest(BaseModel):
    count: int = Field(default=1, ge=1, le=100_000)
    #: The day the runs happened. Today, Paris time, when left out.
    occurred_on: date | None = None
    #: One of the case's targets, by name. Left out when the runs serve none.
    target_name: str | None = Field(default=None, max_length=255)


class UsageExecutionResponse(BaseModel):
    code: str
    occurred_on: date
    count: int
    target_name: str | None
    source: ExecutionSource
    #: Runs the case has logged that month, these included.
    month_total: int


class MintUsageCaseKeyRequest(BaseModel):
    """An automation's own key: it logs the runs of this case and of no other."""

    #: What the automation is called, as the table of keys will read it.
    name: str = Field(min_length=1, max_length=NAME_MAX_LENGTH)
    #: One of the case's targets, when the automation serves only that team.
    target_name: str | None = Field(default=None, max_length=255)
    #: The last day the key works, Paris time. Never expires when left out.
    expires_on: date | None = None
