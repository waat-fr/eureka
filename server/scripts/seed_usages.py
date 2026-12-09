"""Seeds the demonstration use cases, their champions and their answers.

Reads `scripts/demo_usages.json`, the cases the client's mock-up was built on,
in the shape the API speaks. Replayable: a case whose code is already there is
left alone, an account that exists keeps its role, and nothing is written
twice.

- one TEAMMATE per champion label (« Champion Tertiaire » →
  `champion.tertiaire@waat.fr`); « Super champion » and « Comité IA » are the
  account `DEV_EMAIL` names, an administrator;
- the cases with their codes, targets and history, dated as the file dates
  them;
- `build_hours` as one time entry, in the month the case was filed, by its
  champion;
- the runs: a target whose counter is a number gets that many this month, and
  CU-2026-004 ran three and four months back and not since — the « 0 usage
  depuis 2 mois » alert;
- three months of answers to the monthly question, the current one left open
  for two champions.

The `monthly` gains of the file are not stored: they were the mock-up's, and
the server computes its own from the runs.
"""

import asyncio
import json
import logging
import pathlib
import unicodedata
from datetime import date, datetime, time, timedelta
from decimal import Decimal
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.config import get_settings
from src.core.database import AsyncSessionLocal

# Registered for the foreign keys the models below point at.
from src.modules.api_keys.infrastructure.database.models import (  # noqa: F401
    api_key_models,
)
from src.modules.automation_shares.infrastructure.database.models.automation_share_model import (
    AutomationShareModel,
)
from src.modules.usages.domain.entities.usage_case import (
    Confidence,
    Level,
    Period,
    Pole,
    UsageKind,
    UsageStatus,
)
from src.modules.usages.domain.entities.usage_execution import ExecutionSource
from src.modules.usages.infrastructure.database.models.usage_models import (
    UsageCaseModel,
    UsageExecutionModel,
    UsageStatusHistoryModel,
    UsageTargetModel,
    UsageTimeEntryModel,
)
from src.modules.users.domain.entities.user import Role
from src.modules.users.infrastructure.database.models.user_model import UserModel
from src.shared.utils import clock
from src.shared.utils.months import first_day, previous_month

logging.basicConfig(level=logging.INFO, format="%(message)s")
logger = logging.getLogger("seed-usages")

DEMO_FILE = pathlib.Path(__file__).parent / "demo_usages.json"

#: The labels that name the super champion rather than a champion.
SUPER_CHAMPION = {"Super champion", "Comité IA"}

#: The case whose runs stopped two months ago.
UNUSED = "CU-2026-004"

#: Answers to the monthly question, oldest month first, per champion in the
#: order they are met. `None` leaves the month unanswered.
SHARES: list[tuple[int | None, int | None, int | None]] = [
    (20, 30, 30),
    (10, 20, None),
    (30, 30, 40),
    (0, 10, None),
    (10, 10, 20),
]


def slug(label: str) -> str:
    """« Champion Copropriété » → « copropriete »."""
    decomposed = unicodedata.normalize("NFKD", label)
    plain = "".join(c for c in decomposed if not unicodedata.combining(c)).lower()
    return "-".join(plain.removeprefix("champion").split())


def instant(day: str, minutes: int = 0) -> datetime:
    """Nine in the morning, Paris time, on a day of the file."""
    moment = datetime.combine(date.fromisoformat(day), time(9, 0))
    return clock.as_instant(moment + timedelta(minutes=minutes))


async def super_champion(session: AsyncSession) -> UserModel:
    email = get_settings().dev_email.strip().lower()
    found = await session.execute(select(UserModel).where(UserModel.email == email))
    account = found.scalar_one_or_none()
    if account is None:
        account = UserModel(
            entra_oid=None,
            email=email,
            display_name=f"{email.split('@')[0]} (dev)",
            role=Role.ADMIN,
            is_active=True,
        )
        session.add(account)
        await session.flush()
        logger.info("Super champion cree : %s", email)
    return account


async def champion(session: AsyncSession, label: str) -> UserModel:
    email = f"champion.{slug(label)}@waat.fr"
    found = await session.execute(select(UserModel).where(UserModel.email == email))
    account = found.scalar_one_or_none()
    if account is None:
        first, _, last = label.partition(" ")
        account = UserModel(
            entra_oid=None,
            email=email,
            display_name=label,
            role=Role.TEAMMATE,
            is_active=True,
            first_name=first,
            last_name=last,
        )
        session.add(account)
        await session.flush()
        logger.info("Champion cree : %s", email)
    return account


async def people(session: AsyncSession, cases: list[dict[str, Any]]) -> dict[str, int]:
    """Every label the file names, mapped to an account id."""
    labels = {case["champion"] for case in cases} | {
        line["by"] for case in cases for line in case["history"]
    }
    boss = await super_champion(session)
    named = {label: boss.id for label in labels if label in SUPER_CHAMPION}
    for label in sorted(labels - SUPER_CHAMPION):
        named[label] = (await champion(session, label)).id
    return named


def target_model(row: dict[str, Any], position: int) -> UsageTargetModel:
    return UsageTargetModel(
        position=position,
        name=row["name"],
        people=row["people"],
        frequency=row["frequency"],
        period=Period(row["period"]),
        per_person=row["per_person"],
        minutes_before=row["minutes_before"],
        minutes_after=row["minutes_after"],
        completion_rate=row["completion_rate"],
        confidence=Confidence(row["confidence"]),
        expected_frequency=row["expected_frequency"],
        expected_minutes_saved=row["expected_minutes_saved"],
    )


async def seed_case(
    session: AsyncSession, row: dict[str, Any], named: dict[str, int]
) -> bool:
    code = row["id"]
    exists = await session.execute(
        select(UsageCaseModel.id).where(UsageCaseModel.code == code)
    )
    if exists.scalar_one_or_none() is not None:
        return False

    champion_id = named[row["champion"]]
    creator = named[row["history"][0]["by"]] if row["history"] else champion_id
    case = UsageCaseModel(
        code=code,
        name=row["name"],
        kind=UsageKind(row["kind"]),
        pole=Pole(row["pole"]),
        status=UsageStatus(row["status"]),
        level=Level(row["level"]) if row.get("level") else None,
        champion_id=champion_id,
        owner=row["owner"],
        created_by_id=creator,
        created_at=instant(row["created_on"]),
        entry=row["entry"],
        qualification=row["qualification"],
        checkpoint=row["checkpoint"],
        test=row["test"],
        next_review=(
            date.fromisoformat(row["next_review"]) if row.get("next_review") else None
        ),
        interested=row.get("interested", 0),
    )
    case.targets = [target_model(t, i) for i, t in enumerate(row["targets"])]
    case.history = [
        UsageStatusHistoryModel(
            at=instant(line["date"], minutes=index),
            status=UsageStatus(line["status"]),
            by_id=named[line["by"]],
            reason=line["reason"],
        )
        for index, line in enumerate(row["history"])
    ]
    session.add(case)
    await session.flush()

    if row.get("build_hours"):
        await session.execute(
            insert(UsageTimeEntryModel)
            .values(
                case_id=case.id,
                user_id=champion_id,
                month=first_day(date.fromisoformat(row["created_on"])),
                hours=Decimal(str(row["build_hours"])),
                note="Construction et test, repris de la démonstration.",
            )
            .on_conflict_do_nothing(constraint="uq_usage_time_entry")
        )
    return True


async def link_cases(session: AsyncSession, rows: list[dict[str, Any]]) -> None:
    """Merges and possible duplicates, once every case has an id."""
    ids = dict(
        (await session.execute(select(UsageCaseModel.code, UsageCaseModel.id))).all()
    )
    for row in rows:
        case = await session.get(UsageCaseModel, ids[row["id"]])
        assert case is not None
        if row.get("merged_into"):
            case.merged_into_id = ids.get(row["merged_into"])
        if row.get("possible_duplicate_of"):
            case.possible_duplicate_of_id = ids.get(row["possible_duplicate_of"])


async def seed_runs(
    session: AsyncSession, rows: list[dict[str, Any]], named: dict[str, int]
) -> int:
    """Runs where the file reads a counter, and the old runs of the unused case."""
    today = clock.today()
    this_month = first_day(today)
    written = 0
    for row in rows:
        case_id = (
            await session.execute(
                select(UsageCaseModel.id).where(UsageCaseModel.code == row["id"])
            )
        ).scalar_one()
        already = (
            await session.execute(
                select(func.count())
                .select_from(UsageExecutionModel)
                .where(UsageExecutionModel.case_id == case_id)
            )
        ).scalar_one()
        if already:
            continue
        by = named[row["champion"]]
        planned: list[tuple[date, str | None, int]] = [
            (today, target["name"], target["counter"])
            for target in row["targets"]
            if isinstance(target.get("counter"), int) and target["counter"] > 0
        ]
        if row["id"] == UNUSED and row["targets"]:
            name = row["targets"][0]["name"]
            three_back = previous_month(previous_month(previous_month(this_month)))
            planned += [
                (previous_month(three_back) + timedelta(days=9), name, 18),
                (three_back + timedelta(days=11), name, 22),
            ]
        for day, target_name, count in planned:
            session.add(
                UsageExecutionModel(
                    case_id=case_id,
                    target_name=target_name,
                    occurred_on=day,
                    count=count,
                    source=ExecutionSource.HUMAN,
                    recorded_by_id=by,
                )
            )
            written += 1
    return written


async def seed_shares(session: AsyncSession, named: dict[str, int]) -> None:
    current = first_day(clock.today())
    months = [previous_month(previous_month(current)), previous_month(current), current]
    champions = sorted(
        user_id for label, user_id in named.items() if label not in SUPER_CHAMPION
    )
    for user_id, answers in zip(champions, SHARES, strict=False):
        for month, share in zip(months, answers, strict=True):
            if share is None:
                continue
            await session.execute(
                insert(AutomationShareModel)
                .values(
                    user_id=user_id,
                    month=month,
                    share=share,
                    answered_at=clock.as_instant(
                        datetime.combine(month + timedelta(days=4), time(17, 30))
                    ),
                )
                .on_conflict_do_nothing(constraint="uq_automation_share_month")
            )


async def main() -> None:
    demo = json.loads(DEMO_FILE.read_text(encoding="utf-8"))
    rows: list[dict[str, Any]] = demo["cases"]
    async with AsyncSessionLocal() as session:
        named = await people(session, rows)
        created = [row["id"] for row in rows if await seed_case(session, row, named)]
        await session.flush()
        await link_cases(session, rows)
        runs = await seed_runs(session, rows, named)
        await seed_shares(session, named)
        await session.commit()

    logger.info("Cas crees            : %s", len(created))
    logger.info("Lignes d'execution   : %s", runs)
    logger.info("Seed des usages termine (%s).", clock.today())


if __name__ == "__main__":
    asyncio.run(main())
