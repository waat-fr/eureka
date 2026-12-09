"""Reading the register back, against a real PostgreSQL database."""

from datetime import date, datetime

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.audit_logs.domain.entities.audit_log import (
    AuditAction,
    AuditLog,
    AuditLogFilter,
)
from src.modules.audit_logs.infrastructure.database.repositories.audit_log_repository_impl import (
    SqlAuditLogRepository,
)
from src.modules.users.domain.entities.user import Role, User
from src.modules.users.infrastructure.database.repositories.user_repository_impl import (
    SqlUserRepository,
)
from src.shared.utils import clock

pytestmark = pytest.mark.db


async def a_teammate(session: AsyncSession, oid: str) -> int:
    person = await SqlUserRepository(session).add(
        User(
            id=None,
            entra_oid=oid,
            email=f"{oid}@waat.fr",
            display_name=oid,
            role=Role.TEAMMATE,
        )
    )
    assert person.id is not None
    return person.id


def an_identity_change(target_user_id: int, at: datetime) -> AuditLog:
    """A gesture naming one person on both sides: they changed their own sheet."""
    return AuditLog(
        action=AuditAction.USER_IDENTITY_UPDATE,
        actor_id=target_user_id,
        target_user_id=target_user_id,
        at=clock.as_instant(at),
    )


@pytest.mark.asyncio
async def test_the_whole_register_is_narrowed_by_what_was_asked(
    db_session: AsyncSession,
) -> None:
    """The criteria answer together, and the tally counts the same window.

    A count taken over the whole register beside a narrowed page would promise
    pages that are not there, and « Voir plus » would never stop offering.
    """
    repository = SqlAuditLogRepository(db_session)
    mine = await a_teammate(db_session, "oid-narrowed-mine")
    theirs = await a_teammate(db_session, "oid-narrowed-theirs")
    for actor, action, at in (
        (mine, AuditAction.API_KEY_REVOKE, datetime(2026, 9, 10, 9, 0)),
        (mine, AuditAction.API_KEY_CREATE, datetime(2026, 9, 10, 9, 0)),
        (theirs, AuditAction.API_KEY_REVOKE, datetime(2026, 9, 10, 9, 0)),
        (mine, AuditAction.API_KEY_REVOKE, datetime(2026, 8, 1, 9, 0)),
    ):
        await repository.add(
            AuditLog(action=action, actor_id=actor, at=clock.as_instant(at))
        )

    kept = AuditLogFilter(
        since=clock.opens(date(2026, 9, 1)),
        until=clock.closes(date(2026, 9, 30)),
        actions=[AuditAction.API_KEY_REVOKE],
        actor_id=mine,
    )
    page = await repository.list_all(limit=50, offset=0, kept=kept)

    assert [log.action for log in page] == [AuditAction.API_KEY_REVOKE]
    assert await repository.count_all(kept) == 1


@pytest.mark.asyncio
async def test_a_period_given_in_days_holds_both_of_its_ends(
    db_session: AsyncSession,
) -> None:
    """« du 3 au 3 » reads the 3rd, at either end of the day."""
    repository = SqlAuditLogRepository(db_session)
    person = await a_teammate(db_session, "oid-both-ends")
    for at in (
        datetime(2026, 9, 3, 0, 5),
        datetime(2026, 9, 3, 23, 55),
        datetime(2026, 9, 4, 0, 5),
    ):
        await repository.add(
            AuditLog(
                action=AuditAction.API_KEY_CREATE,
                actor_id=person,
                at=clock.as_instant(at),
            )
        )

    kept = AuditLogFilter(
        since=clock.opens(date(2026, 9, 3)),
        until=clock.closes(date(2026, 9, 3)),
        actor_id=person,
    )

    assert await repository.count_all(kept) == 2


@pytest.mark.asyncio
async def test_asking_for_no_gesture_at_all_answers_nothing(
    db_session: AsyncSession,
) -> None:
    """A reader who cleared every box is not handed the register back."""
    repository = SqlAuditLogRepository(db_session)
    person = await a_teammate(db_session, "oid-no-gesture")
    await repository.add(
        AuditLog(action=AuditAction.API_KEY_CREATE, actor_id=person, at=clock.now())
    )

    kept = AuditLogFilter(actions=[])

    assert await repository.list_all(limit=50, offset=0, kept=kept) == []
    assert await repository.count_all(kept) == 0


@pytest.mark.asyncio
async def test_a_value_longer_than_a_line_is_kept_whole(
    db_session: AsyncSession,
) -> None:
    """What a field moved to is stored as it was typed, however long.

    A list of scopes runs well past the width of a sentence, and a column
    that refused it would turn an ordinary edit into a 500.
    """
    repository = SqlAuditLogRepository(db_session)
    person = await a_teammate(db_session, "oid-long-value")
    scopes = ", ".join(f"resource{rank}:read" for rank in range(40))

    await repository.add(
        AuditLog(
            action=AuditAction.API_KEY_UPDATE,
            actor_id=person,
            new_value=scopes,
            payload={"field": "scopes"},
        )
    )

    page = await repository.list_all(limit=50, offset=0)
    assert [log.new_value for log in page] == [scopes]


@pytest.mark.asyncio
async def test_a_teammate_s_log_holds_both_sides_of_their_id(
    db_session: AsyncSession,
) -> None:
    """What they did, and what was done to them — and nothing else."""
    repository = SqlAuditLogRepository(db_session)
    her = await a_teammate(db_session, "oid-her")
    somebody_else = await a_teammate(db_session, "oid-else")
    await repository.add(
        AuditLog(
            action=AuditAction.API_KEY_CREATE,
            actor_id=her,
            at=clock.as_instant(datetime(2026, 9, 1, 9, 0)),
        )
    )
    await repository.add(
        AuditLog(
            action=AuditAction.USER_ROLE_CHANGE,
            actor_id=somebody_else,
            target_user_id=her,
            at=clock.as_instant(datetime(2026, 9, 2, 9, 0)),
        )
    )
    await repository.add(
        AuditLog(
            action=AuditAction.API_KEY_CREATE,
            actor_id=somebody_else,
            at=clock.as_instant(datetime(2026, 9, 3, 9, 0)),
        )
    )

    page = await repository.list_for_user(her, limit=50, offset=0)

    assert [log.action for log in page] == [
        AuditAction.USER_ROLE_CHANGE,
        AuditAction.API_KEY_CREATE,
    ]
    assert await repository.count_for_user(her) == 2


@pytest.mark.asyncio
async def test_a_teammate_s_log_is_paged_and_counted_whole(
    db_session: AsyncSession,
) -> None:
    repository = SqlAuditLogRepository(db_session)
    person = await a_teammate(db_session, "oid-paged")
    for day in range(1, 6):
        await repository.add(an_identity_change(person, datetime(2026, 9, day, 9, 0)))

    page = await repository.list_for_user(person, limit=2, offset=2)

    assert [clock.as_instant(log.at).day for log in page] == [3, 2]
    assert await repository.count_for_user(person) == 5


@pytest.mark.asyncio
async def test_a_teammate_s_log_counts_a_line_once_when_it_names_them_twice(
    db_session: AsyncSession,
) -> None:
    """Changing one's own sheet names oneself on both sides of the line."""
    repository = SqlAuditLogRepository(db_session)
    person = await a_teammate(db_session, "oid-twice")
    await repository.add(an_identity_change(person, datetime(2026, 9, 3, 9, 0)))

    assert len(await repository.list_for_user(person, limit=50, offset=0)) == 1
    assert await repository.count_for_user(person) == 1
