"""The whole log, read from outside.

A teammate's panel answers « what happened to this person ». This answers
« what happened », with nothing sorted out — the question an archive puts.
"""

from datetime import datetime

import pytest

from src.modules.audit_logs.application.use_cases.list_audit_log import (
    ListAuditLogUseCase,
)
from src.modules.audit_logs.domain.entities.audit_log import (
    AuditAction,
    AuditLog,
    AuditLogFilter,
)
from src.modules.users.domain.entities.user import Role, User
from tests.helpers.in_memory_repositories import (
    InMemoryAuditLogRepository,
    InMemoryUserRepository,
)

ALICE = User(
    id=1, entra_oid="oid-1", email="a@waat.fr", display_name="A. Ba", role=Role.TEAMMATE
)
BOB = User(
    id=2,
    entra_oid="oid-2",
    email="b@waat.fr",
    display_name="B. Cy",
    is_active=False,
    role=Role.TEAMMATE,
)


def a_line(at: datetime, actor_id: int = 1) -> AuditLog:
    return AuditLog(action=AuditAction.API_KEY_CREATE, actor_id=actor_id, at=at)


async def use_case(lines: list[AuditLog]) -> ListAuditLogUseCase:
    logs = InMemoryAuditLogRepository()
    for line in lines:
        await logs.add(line)
    return ListAuditLogUseCase(logs, InMemoryUserRepository([ALICE, BOB]))


@pytest.mark.asyncio
async def test_the_log_comes_back_most_recent_first() -> None:
    case = await use_case([a_line(datetime(2026, 9, 1)), a_line(datetime(2026, 9, 20))])

    page = await case.execute(limit=10, offset=0)

    assert [line.log.at for line in page.entries] == [
        datetime(2026, 9, 20),
        datetime(2026, 9, 1),
    ]


@pytest.mark.asyncio
async def test_nothing_is_sorted_out_on_the_way() -> None:
    # A log that decided what deserved to be in it would stop answering the
    # question one opens it with.
    case = await use_case([a_line(datetime(2026, 9, 1)) for _ in "ab"])

    assert len(((await case.execute(limit=10, offset=0))).entries) == 2


@pytest.mark.asyncio
async def test_a_page_says_how_long_the_log_is() -> None:
    # A reader knows from the first call how much is left to fetch.
    case = await use_case([a_line(datetime(2026, 9, day)) for day in (1, 2, 3)])

    page = await case.execute(limit=2, offset=0)

    assert len(page.entries) == 2
    assert page.total == 3


@pytest.mark.asyncio
async def test_a_reader_asks_only_for_what_came_after_it_last_looked() -> None:
    case = await use_case([a_line(datetime(2026, 9, 1)), a_line(datetime(2026, 9, 20))])

    page = await case.execute(
        limit=10, offset=0, kept=AuditLogFilter(since=datetime(2026, 9, 10))
    )

    assert [line.log.at for line in page.entries] == [datetime(2026, 9, 20)]
    assert page.total == 1


@pytest.mark.asyncio
async def test_a_deactivated_teammate_still_signs_what_they_did() -> None:
    case = await use_case([a_line(datetime(2026, 9, 1), actor_id=2)])

    page = await case.execute(limit=10, offset=0)

    assert page.entries[0].actor is not None
    assert page.entries[0].actor.label == "B. Cy"


@pytest.mark.asyncio
async def test_a_line_whose_author_is_gone_names_nobody() -> None:
    """The line stays rather than being dropped: that would rewrite history."""
    case = await use_case([a_line(datetime(2026, 9, 1), actor_id=99)])

    [line] = (await case.execute(limit=10, offset=0)).entries

    assert line.actor is None
