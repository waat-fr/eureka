"""A use case the champions bring up, and what the super champion keeps of it.

One case, several targets: the programme's data dictionary (U1.1 to U1.4)
counts a case once and its gain team by team. The four sheets a case carries —
the entry, the qualification, the checkpoint and the test — are documents the
screens fill in field by field; the domain stores them whole and reads one
field of them only, the description a name is drawn from.
"""

from dataclasses import dataclass, field
from datetime import date, datetime
from enum import StrEnum
from typing import Any

from src.shared.exceptions.domain_exceptions import ConflictError, ValidationError
from src.shared.utils import clock

#: How long a name drawn from a description may run.
NAME_MAX_LENGTH = 60


class UsageKind(StrEnum):
    """What the champion brings: a need, or something already in place."""

    NEED = "need"
    IN_PLACE = "in_place"


class Pole(StrEnum):
    OPERATIONS = "operations"
    SUPPORT = "support"
    CUSTOMER_SERVICE = "customer_service"
    TERTIARY = "tertiary"
    CO_OWNERSHIP = "co_ownership"
    LANDLORDS = "landlords"


class UsageStatus(StrEnum):
    """Where a case stands, in the order it travels the board, then its exits."""

    NEED = "need"
    REPORTED = "reported"
    QUALIFYING = "qualifying"
    IN_DEVELOPMENT = "in_development"
    TESTING = "testing"
    KEPT = "kept"
    RECOMMENDED = "recommended"
    PROJECT = "project"
    ABANDONED = "abandoned"
    MERGED = "merged"
    WITHDRAWN = "withdrawn"

    @property
    def is_deployed(self) -> bool:
        """« Déployé » in the KPI referential, « Gardé » in U1.4: kept or recommended."""
        return self in (UsageStatus.KEPT, UsageStatus.RECOMMENDED)


class Level(StrEnum):
    N0 = "N0"
    N1 = "N1"
    N2 = "N2"
    N3 = "N3"


class Period(StrEnum):
    DAY = "day"
    WEEK = "week"
    MONTH = "month"


class Confidence(StrEnum):
    """How a figure was obtained. The gain discounts what was not measured."""

    MEASURED = "measured"
    ESTIMATED = "estimated"
    DECLARED = "declared"

    @property
    def weight(self) -> float:
        return {"measured": 1.0, "estimated": 0.75, "declared": 0.5}[self.value]


#: A sheet as the screens write it: a document the domain carries whole.
Sheet = dict[str, Any]


@dataclass
class UsageTarget:
    """One team a case serves, and what it saves them."""

    name: str
    people: int
    frequency: float
    period: Period
    per_person: bool
    minutes_before: float
    minutes_after: float
    completion_rate: float
    confidence: Confidence
    expected_frequency: float
    expected_minutes_saved: float

    def __post_init__(self) -> None:
        self.name = self.name.strip()
        if not self.name:
            raise ValidationError("A target must be named.")
        if not 0 <= self.completion_rate <= 1:
            raise ValidationError("A completion rate lies between 0 and 1.")
        numbers = (
            self.people,
            self.frequency,
            self.minutes_before,
            self.minutes_after,
            self.expected_frequency,
            self.expected_minutes_saved,
        )
        if any(value < 0 for value in numbers):
            raise ValidationError("A target counts nothing below zero.")


@dataclass
class StatusLine:
    """One line of a case's history: a status, when, by whom, and why."""

    at: datetime
    status: UsageStatus
    by_id: int | None
    reason: str
    id: int | None = None


def validate_targets(targets: list[UsageTarget]) -> list[UsageTarget]:
    """Two targets of one case never carry the same name: it is how they are told."""
    names = [target.name.casefold() for target in targets]
    if len(names) != len(set(names)):
        raise ValidationError("Two targets of one case cannot share a name.")
    return targets


@dataclass
class UsageCase:
    """A use case, from the entry sheet to its exit."""

    id: int | None
    code: str
    name: str
    kind: UsageKind
    pole: Pole
    status: UsageStatus
    #: Who the sheet belongs to: the champion who brought it, or for whom a
    #: manager filed it.
    champion_id: int | None
    #: Who maintains it, in words: « Engineering » is no account.
    owner: str
    created_by_id: int
    entry: Sheet
    qualification: Sheet = field(default_factory=dict)
    checkpoint: Sheet = field(default_factory=dict)
    test: Sheet = field(default_factory=dict)
    level: Level | None = None
    created_at: datetime = field(default_factory=clock.now)
    next_review: date | None = None
    possible_duplicate_of_id: int | None = None
    merged_into_id: int | None = None
    interested: int = 0
    targets: list[UsageTarget] = field(default_factory=list)
    history: list[StatusLine] = field(default_factory=list)

    def __post_init__(self) -> None:
        self.name = self.name.strip()
        if not self.name:
            raise ValidationError("A use case must be named.")
        self.owner = self.owner.strip()

    @classmethod
    def file(
        cls,
        code: str,
        kind: UsageKind,
        pole: Pole,
        entry: Sheet,
        champion_id: int | None,
        created_by_id: int,
        owner: str,
        name: str | None = None,
        at: datetime | None = None,
    ) -> "UsageCase":
        """A sheet just handed in: a need waits, a case in place is reported."""
        description = str(entry.get("description") or "").strip()
        if not description:
            raise ValidationError("An entry sheet must describe the use case.")
        moment = at or clock.now()
        status = UsageStatus.NEED if kind is UsageKind.NEED else UsageStatus.REPORTED
        return cls(
            id=None,
            code=code,
            name=(name or "").strip() or name_from(description),
            kind=kind,
            pole=pole,
            status=status,
            champion_id=champion_id,
            owner=owner,
            created_by_id=created_by_id,
            entry=entry,
            created_at=moment,
            history=[
                StatusLine(at=moment, status=status, by_id=created_by_id, reason="")
            ],
        )

    def is_visible_to(self, user_id: int, is_manager: bool) -> bool:
        """A manager reads every case; a champion, those that are theirs."""
        return is_manager or user_id in (self.champion_id, self.created_by_id)

    def change_status(
        self,
        status: UsageStatus,
        reason: str,
        by_id: int,
        at: datetime,
        merged_into: "UsageCase | None" = None,
    ) -> UsageStatus:
        """Moves the case, and writes why. Hands back where it stood.

        A status is the trace of a decision, so a move without a reason is
        refused. A merge names the case it folds into, never itself, and adds
        one to that case's interest: one more team asked for the same thing.
        """
        reason = reason.strip()
        if not reason:
            raise ValidationError("A change of status says why.")
        if status is self.status:
            raise ConflictError(f"The case is already « {status.value} ».")
        if status is UsageStatus.MERGED:
            if merged_into is None:
                raise ValidationError("A merge names the case it folds into.")
            if merged_into is self or (
                merged_into.id is not None and merged_into.id == self.id
            ):
                raise ValidationError("A case cannot be merged into itself.")
            merged_into.interested += 1
            self.merged_into_id = merged_into.id
        elif merged_into is not None:
            raise ValidationError("Only a merge names another case.")

        previous = self.status
        self.status = status
        self.history.append(
            StatusLine(at=at, status=status, by_id=by_id, reason=reason)
        )
        return previous

    def target_named(self, name: str) -> str:
        """One of the case's targets, as the case spells it.

        Case aside: « adv » finds « ADV ». A name the case does not hold is
        refused rather than kept, since a run or a key naming a team the case
        does not serve would count for nobody.
        """
        wanted = name.strip().casefold()
        for target in self.targets:
            if target.name.casefold() == wanted:
                return target.name
        raise ValidationError(f"« {name.strip()} » is not a target of {self.code}.")

    def replace_targets(self, targets: list[UsageTarget]) -> None:
        self.targets = validate_targets(list(targets))

    @property
    def last_change(self) -> StatusLine | None:
        return self.history[-1] if self.history else None


def name_from(description: str) -> str:
    """The first sentence of a description, cut to what a card can hold.

    Cut on a word, with an ellipsis that says it was cut: a name ending
    mid-word reads as a typo.
    """
    text = " ".join(description.split())
    for index, character in enumerate(text):
        if character in ".!?" and (index + 1 == len(text) or text[index + 1] == " "):
            text = text[:index]
            break
    text = text.strip()
    if len(text) <= NAME_MAX_LENGTH:
        return text
    cut = text[: NAME_MAX_LENGTH - 1]
    if " " in cut:
        cut = cut.rsplit(" ", 1)[0]
    return cut.rstrip(" ,;:") + "…"


def case_code(year: int, sequence: int) -> str:
    """« CU-2027-003 »: the year the case was filed, and its rank in that year."""
    return f"CU-{year}-{sequence:03d}"
