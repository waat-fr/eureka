"""The monthly question, asked of the champions and read by the super champion."""

from datetime import date

import pytest

from src.modules.audit_logs.domain.entities.audit_log import AuditAction
from src.modules.automation_shares.application.dtos.automation_share_dtos import (
    AnswerAutomationShareCommand,
)
from src.modules.automation_shares.application.use_cases.answer_automation_share import (
    AnswerAutomationShareUseCase,
)
from src.modules.automation_shares.application.use_cases.get_automation_share_report import (
    GetAutomationShareReportUseCase,
)
from src.modules.automation_shares.application.use_cases.get_my_automation_share import (
    GetMyAutomationShareUseCase,
)
from src.modules.automation_shares.domain.entities.automation_share import (
    AutomationShare,
    answerable_months,
)
from src.modules.users.domain.entities.user import Role, User
from src.shared.exceptions.domain_exceptions import (
    ForbiddenActionError,
    ValidationError,
)
from src.shared.utils import clock
from src.shared.utils.months import first_day, previous_month
from tests.helpers.in_memory_repositories import (
    InMemoryAuditLogRepository,
    InMemoryAutomationShareRepository,
    InMemoryUserRepository,
)

CHAMPION = User(
    id=1, entra_oid="o1", email="c@waat.fr", display_name="C. Ham", role=Role.TEAMMATE
)
SECOND = User(
    id=2, entra_oid="o2", email="d@waat.fr", display_name="D. Eux", role=Role.TEAMMATE
)
SUPER = User(
    id=3, entra_oid="o3", email="s@waat.fr", display_name="S. Up", role=Role.MANAGER
)

THIS_MONTH = first_day(clock.today())


Repos = tuple[
    InMemoryAutomationShareRepository,
    InMemoryUserRepository,
    InMemoryAuditLogRepository,
]


@pytest.fixture
def world() -> Repos:
    return (
        InMemoryAutomationShareRepository(),
        InMemoryUserRepository([CHAMPION, SECOND, SUPER]),
        InMemoryAuditLogRepository(),
    )


def test_a_share_is_one_of_five() -> None:
    with pytest.raises(ValidationError):
        AutomationShare(id=None, user_id=1, month=THIS_MONTH, share=15)


def test_the_month_before_can_still_be_answered() -> None:
    assert answerable_months(date(2027, 1, 12)) == (
        date(2027, 1, 1),
        date(2026, 12, 1),
    )


async def test_a_champion_answers_and_answering_again_replaces(world: Repos) -> None:
    shares, users, audit = world
    answer = AnswerAutomationShareUseCase(shares, users, audit)
    await answer.execute(AnswerAutomationShareCommand(1, THIS_MONTH, 20))
    await answer.execute(AnswerAutomationShareCommand(1, THIS_MONTH, 30))

    mine = await GetMyAutomationShareUseCase(shares).execute(CHAMPION)
    assert (mine.share, mine.asked) == (30, True)
    assert [(log.action, log.old_value) for log in audit.logs][-1] == (
        AuditAction.AUTOMATION_SHARE_ANSWER,
        "20",
    )


async def test_a_manager_is_not_asked(world: Repos) -> None:
    shares, users, audit = world
    mine = await GetMyAutomationShareUseCase(shares).execute(SUPER)
    assert mine.asked is False
    with pytest.raises(ForbiddenActionError):
        await AnswerAutomationShareUseCase(shares, users, audit).execute(
            AnswerAutomationShareCommand(3, THIS_MONTH, 10)
        )


async def test_two_months_back_is_too_late(world: Repos) -> None:
    shares, users, audit = world
    too_old = previous_month(previous_month(THIS_MONTH))
    with pytest.raises(ValidationError):
        await AnswerAutomationShareUseCase(shares, users, audit).execute(
            AnswerAutomationShareCommand(1, too_old, 10)
        )


async def test_the_report_counts_champions_and_averages_answers(world: Repos) -> None:
    shares, users, audit = world
    await AnswerAutomationShareUseCase(shares, users, audit).execute(
        AnswerAutomationShareCommand(1, THIS_MONTH, 20)
    )
    report = await GetAutomationShareReportUseCase(shares, users).execute(THIS_MONTH)
    assert (report.champions, report.answered, report.average) == (2, 1, 20)
    assert report.answers[0].user is CHAMPION
