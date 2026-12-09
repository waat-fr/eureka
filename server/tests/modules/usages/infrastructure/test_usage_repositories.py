"""The use cases module against a real PostgreSQL."""

from datetime import date

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.automation_shares.domain.entities.automation_share import (
    AutomationShare,
)
from src.modules.automation_shares.infrastructure.database.repositories.automation_share_repository_impl import (
    SqlAutomationShareRepository,
)
from src.modules.usages.domain.entities.usage_case import (
    Confidence,
    Period,
    Pole,
    UsageCase,
    UsageKind,
    UsageStatus,
    UsageTarget,
)
from src.modules.usages.domain.entities.usage_execution import (
    ExecutionSource,
    UsageExecution,
)
from src.modules.usages.domain.entities.usage_time_entry import UsageTimeEntry
from src.modules.usages.infrastructure.database.repositories.usage_repositories_impl import (
    SqlUsageCaseRepository,
    SqlUsageExecutionRepository,
    SqlUsageTimeRepository,
)
from src.modules.users.domain.entities.user import Role, User
from src.modules.users.infrastructure.database.repositories.user_repository_impl import (
    SqlUserRepository,
)
from src.shared.utils import clock

pytestmark = pytest.mark.db


async def a_champion(session: AsyncSession) -> int:
    user = await SqlUserRepository(session).add(
        User(
            id=None,
            entra_oid="oid-champion",
            email="champion.test@waat.fr",
            display_name="Champion Test",
            role=Role.TEAMMATE,
        )
    )
    assert user.id is not None
    return user.id


def a_case(code: str, champion_id: int) -> UsageCase:
    return UsageCase.file(
        code=code,
        kind=UsageKind.IN_PLACE,
        pole=Pole.OPERATIONS,
        entry={"description": "Lire les photos de disjoncteur.", "who": 1},
        champion_id=champion_id,
        created_by_id=champion_id,
        owner="Champion Test",
    )


TARGET = UsageTarget(
    name="Chargés d'études IRVE",
    people=9,
    frequency=1,
    period=Period.DAY,
    per_person=True,
    minutes_before=20,
    minutes_after=5,
    completion_rate=0.9,
    confidence=Confidence.MEASURED,
    expected_frequency=1,
    expected_minutes_saved=15,
)


async def test_a_case_round_trips_with_targets_and_history(
    db_session: AsyncSession,
) -> None:
    champion = await a_champion(db_session)
    cases = SqlUsageCaseRepository(db_session)
    case = await cases.add(a_case("CU-2027-041", champion))
    case.replace_targets([TARGET])
    case.change_status(UsageStatus.KEPT, "N0, gardé d'emblée", champion, clock.now())
    case.qualification = {"reason": "Seuil atteint"}
    await cases.update(case)

    db_session.expunge_all()
    read = await cases.get_by_code("cu-2027-041")
    assert read is not None
    assert [t.name for t in read.targets] == ["Chargés d'études IRVE"]
    assert [line.status for line in read.history] == [
        UsageStatus.REPORTED,
        UsageStatus.KEPT,
    ]
    assert read.qualification == {"reason": "Seuil atteint"}
    assert await cases.list_for_member(champion) != []
    assert await cases.last_sequence(2027) >= 41


async def test_runs_are_tallied_by_month_and_target(db_session: AsyncSession) -> None:
    champion = await a_champion(db_session)
    case = await SqlUsageCaseRepository(db_session).add(a_case("CU-2027-042", champion))
    assert case.id is not None
    runs = SqlUsageExecutionRepository(db_session)
    for day, count in (
        (date(2027, 3, 2), 2),
        (date(2027, 3, 20), 3),
        (date(2027, 4, 1), 1),
    ):
        await runs.add(
            UsageExecution(
                id=None,
                case_id=case.id,
                occurred_on=day,
                count=count,
                source=ExecutionSource.HUMAN,
                recorded_by_id=champion,
            )
        )
    tallies = {(t.month, t.count) for t in await runs.tally([case.id])}
    assert tallies == {(date(2027, 3, 1), 5), (date(2027, 4, 1), 1)}


async def test_time_declared_again_replaces(db_session: AsyncSession) -> None:
    champion = await a_champion(db_session)
    case = await SqlUsageCaseRepository(db_session).add(a_case("CU-2027-043", champion))
    assert case.id is not None
    times = SqlUsageTimeRepository(db_session)
    for hours in (2.0, 4.25):
        await times.upsert(
            UsageTimeEntry(
                id=None,
                case_id=case.id,
                user_id=champion,
                month=date(2027, 3, 1),
                hours=hours,
            )
        )
    entries = await times.list_for_cases([case.id])
    assert [e.hours for e in entries] == [4.25]


async def test_an_answer_given_again_replaces(db_session: AsyncSession) -> None:
    champion = await a_champion(db_session)
    shares = SqlAutomationShareRepository(db_session)
    for share in (10, 30):
        await shares.upsert(
            AutomationShare(
                id=None, user_id=champion, month=date(2027, 3, 1), share=share
            )
        )
    answers = await shares.list_for_month(date(2027, 3, 1))
    assert [a.share for a in answers] == [30]
