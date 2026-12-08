"""Schemas of the monthly question."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

from src.shared.utils.months import MONTH_PATTERN

#: The five answers, in percent of the month.
Share = Literal[0, 10, 20, 30, 40]


class MyAutomationShareResponse(BaseModel):
    #: The month asked about: the current one, Paris time.
    month: str
    share: int | None
    answered_at: datetime | None
    #: Whether this account is asked at all: champions only.
    asked: bool


class AnswerAutomationShareRequest(BaseModel):
    #: The current month, or the one before for a late answer.
    month: str = Field(pattern=MONTH_PATTERN, examples=["2027-03"])
    share: Share


class AutomationShareAnswerResponse(BaseModel):
    month: str
    share: int
    answered_at: datetime


class AutomationSharePerson(BaseModel):
    id: int
    display_name: str
    initials: str


class AutomationShareLine(BaseModel):
    user: AutomationSharePerson | None
    share: int
    answered_at: datetime


class AutomationShareReportResponse(BaseModel):
    month: str
    #: How many champions were asked: the active accounts at « TEAMMATE ».
    champions: int
    answered: int
    average: float | None
    #: How many answered each share: « "0" », « "10" »… every share present.
    distribution: dict[str, int]
    answers: list[AutomationShareLine]
