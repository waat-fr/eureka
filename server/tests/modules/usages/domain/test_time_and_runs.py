"""Time spent and runs logged: what each refuses."""

from datetime import date

import pytest

from src.modules.usages.domain.entities.usage_execution import (
    ExecutionSource,
    UsageExecution,
)
from src.modules.usages.domain.entities.usage_time_entry import UsageTimeEntry
from src.shared.exceptions.domain_exceptions import ValidationError


def time(hours: float, month: date = date(2027, 3, 1)) -> UsageTimeEntry:
    return UsageTimeEntry(id=None, case_id=1, user_id=1, month=month, hours=hours)


def test_time_is_declared_by_the_quarter_of_an_hour() -> None:
    assert time(1.75).hours == 1.75
    with pytest.raises(ValidationError):
        time(1.1)


def test_time_spent_is_never_negative() -> None:
    with pytest.raises(ValidationError):
        time(-1)


def test_time_is_held_on_the_first_of_its_month() -> None:
    assert time(1, month=date(2027, 3, 17)).month == date(2027, 3, 1)


def run(count: int, source: ExecutionSource = ExecutionSource.HUMAN) -> UsageExecution:
    return UsageExecution(
        id=None,
        case_id=1,
        occurred_on=date(2027, 3, 4),
        count=count,
        source=source,
        recorded_by_id=1,
    )


def test_an_execution_counts_at_least_one_run() -> None:
    with pytest.raises(ValidationError):
        run(0)


def test_runs_reported_by_a_key_name_the_key() -> None:
    with pytest.raises(ValidationError):
        run(1, ExecutionSource.API_KEY)
