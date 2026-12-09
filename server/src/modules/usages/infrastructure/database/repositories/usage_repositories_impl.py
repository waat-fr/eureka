"""SQLAlchemy implementations of the use cases ports."""

from collections.abc import Collection
from datetime import date
from decimal import Decimal

from sqlalchemy import Select, extract, func, or_, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.usages.domain.entities.usage_case import (
    StatusLine,
    UsageCase,
    UsageTarget,
)
from src.modules.usages.domain.entities.usage_execution import (
    ExecutionTally,
    UsageExecution,
)
from src.modules.usages.domain.entities.usage_time_entry import UsageTimeEntry
from src.modules.usages.domain.repositories.usage_repositories import (
    UsageCaseRepository,
    UsageExecutionRepository,
    UsageTimeRepository,
)
from src.modules.usages.infrastructure.database.models.usage_models import (
    UsageCaseModel,
    UsageExecutionModel,
    UsageStatusHistoryModel,
    UsageTargetModel,
    UsageTimeEntryModel,
)
from src.shared.ports.usage_case_labels import UsageCaseLabel, UsageCaseLabels


def _target(model: UsageTargetModel) -> UsageTarget:
    return UsageTarget(
        name=model.name,
        people=model.people,
        frequency=model.frequency,
        period=model.period,
        per_person=model.per_person,
        minutes_before=model.minutes_before,
        minutes_after=model.minutes_after,
        completion_rate=model.completion_rate,
        confidence=model.confidence,
        expected_frequency=model.expected_frequency,
        expected_minutes_saved=model.expected_minutes_saved,
    )


def _target_model(target: UsageTarget, position: int) -> UsageTargetModel:
    return UsageTargetModel(
        position=position,
        name=target.name,
        people=target.people,
        frequency=target.frequency,
        period=target.period,
        per_person=target.per_person,
        minutes_before=target.minutes_before,
        minutes_after=target.minutes_after,
        completion_rate=target.completion_rate,
        confidence=target.confidence,
        expected_frequency=target.expected_frequency,
        expected_minutes_saved=target.expected_minutes_saved,
    )


def _line_model(line: StatusLine) -> UsageStatusHistoryModel:
    return UsageStatusHistoryModel(
        at=line.at, status=line.status, by_id=line.by_id, reason=line.reason
    )


def to_entity(model: UsageCaseModel) -> UsageCase:
    return UsageCase(
        id=model.id,
        code=model.code,
        name=model.name,
        kind=model.kind,
        pole=model.pole,
        status=model.status,
        level=model.level,
        champion_id=model.champion_id,
        owner=model.owner,
        created_by_id=model.created_by_id,
        created_at=model.created_at,
        entry=dict(model.entry or {}),
        qualification=dict(model.qualification or {}),
        checkpoint=dict(model.checkpoint or {}),
        test=dict(model.test or {}),
        next_review=model.next_review,
        possible_duplicate_of_id=model.possible_duplicate_of_id,
        merged_into_id=model.merged_into_id,
        interested=model.interested,
        targets=[_target(target) for target in model.targets],
        history=[
            StatusLine(
                id=line.id,
                at=line.at,
                status=line.status,
                by_id=line.by_id,
                reason=line.reason,
            )
            for line in model.history
        ],
    )


def _write(model: UsageCaseModel, case: UsageCase) -> None:
    model.code = case.code
    model.name = case.name
    model.kind = case.kind
    model.pole = case.pole
    model.status = case.status
    model.level = case.level
    model.champion_id = case.champion_id
    model.owner = case.owner
    model.created_by_id = case.created_by_id
    model.created_at = case.created_at
    model.entry = case.entry
    model.qualification = case.qualification
    model.checkpoint = case.checkpoint
    model.test = case.test
    model.next_review = case.next_review
    model.possible_duplicate_of_id = case.possible_duplicate_of_id
    model.merged_into_id = case.merged_into_id
    model.interested = case.interested


class SqlUsageCaseRepository(UsageCaseRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    def _read(self) -> Select[tuple[UsageCaseModel]]:
        return select(UsageCaseModel).order_by(
            UsageCaseModel.created_at.desc(), UsageCaseModel.id.desc()
        )

    async def add(self, case: UsageCase) -> UsageCase:
        model = UsageCaseModel()
        _write(model, case)
        model.targets = [_target_model(t, i) for i, t in enumerate(case.targets)]
        model.history = [_line_model(line) for line in case.history]
        self._session.add(model)
        await self._session.flush()
        case.id = model.id
        for line, written in zip(case.history, model.history, strict=True):
            line.id = written.id
        return case

    async def update(self, case: UsageCase) -> UsageCase:
        model = await self._session.get(UsageCaseModel, case.id)
        if model is None:  # pragma: no cover — a use case reads before it writes
            raise LookupError(f"No use case {case.id}.")
        _write(model, case)
        model.targets = [_target_model(t, i) for i, t in enumerate(case.targets)]
        fresh = [line for line in case.history if line.id is None]
        written = [_line_model(line) for line in fresh]
        model.history.extend(written)
        await self._session.flush()
        for line, row in zip(fresh, written, strict=True):
            line.id = row.id
        return case

    async def get_by_code(self, code: str) -> UsageCase | None:
        result = await self._session.execute(
            select(UsageCaseModel).where(UsageCaseModel.code == code.strip().upper())
        )
        model = result.scalar_one_or_none()
        return None if model is None else to_entity(model)

    async def get_by_id(self, case_id: int) -> UsageCase | None:
        model = await self._session.get(UsageCaseModel, case_id)
        return None if model is None else to_entity(model)

    async def list_all(self) -> list[UsageCase]:
        result = await self._session.execute(self._read())
        return [to_entity(model) for model in result.scalars().all()]

    async def list_for_member(self, user_id: int) -> list[UsageCase]:
        result = await self._session.execute(
            self._read().where(
                or_(
                    UsageCaseModel.champion_id == user_id,
                    UsageCaseModel.created_by_id == user_id,
                )
            )
        )
        return [to_entity(model) for model in result.scalars().all()]

    async def last_sequence(self, year: int) -> int:
        prefix = f"CU-{year}-"
        result = await self._session.execute(
            select(UsageCaseModel.code).where(UsageCaseModel.code.like(f"{prefix}%"))
        )
        ranks = [
            int(code.removeprefix(prefix))
            for code in result.scalars().all()
            if code.removeprefix(prefix).isdigit()
        ]
        return max(ranks, default=0)


class SqlUsageExecutionRepository(UsageExecutionRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def add(self, execution: UsageExecution) -> UsageExecution:
        model = UsageExecutionModel(
            case_id=execution.case_id,
            target_name=execution.target_name,
            occurred_on=execution.occurred_on,
            count=execution.count,
            source=execution.source,
            api_key_id=execution.api_key_id,
            recorded_by_id=execution.recorded_by_id,
            recorded_at=execution.recorded_at,
        )
        self._session.add(model)
        await self._session.flush()
        execution.id = model.id
        return execution

    async def tally(self, case_ids: Collection[int] | None) -> list[ExecutionTally]:
        year = extract("year", UsageExecutionModel.occurred_on)
        month = extract("month", UsageExecutionModel.occurred_on)
        query = select(
            UsageExecutionModel.case_id,
            UsageExecutionModel.target_name,
            year,
            month,
            func.sum(UsageExecutionModel.count),
        ).group_by(
            UsageExecutionModel.case_id, UsageExecutionModel.target_name, year, month
        )
        if case_ids is not None:
            query = query.where(UsageExecutionModel.case_id.in_(list(case_ids)))
        result = await self._session.execute(query)
        return [
            ExecutionTally(
                case_id=case_id,
                target_name=target_name,
                month=date(int(y), int(m), 1),
                count=int(total),
            )
            for case_id, target_name, y, m, total in result.all()
        ]

    async def last_runs(self, case_ids: Collection[int]) -> dict[int, date]:
        if not case_ids:
            return {}
        result = await self._session.execute(
            select(
                UsageExecutionModel.case_id, func.max(UsageExecutionModel.occurred_on)
            )
            .where(UsageExecutionModel.case_id.in_(list(case_ids)))
            .group_by(UsageExecutionModel.case_id)
        )
        return dict(result.tuples().all())


def _time_entry(model: UsageTimeEntryModel) -> UsageTimeEntry:
    return UsageTimeEntry(
        id=model.id,
        case_id=model.case_id,
        user_id=model.user_id,
        month=model.month,
        hours=float(model.hours),
        note=model.note,
        declared_at=model.declared_at,
    )


class SqlUsageTimeRepository(UsageTimeRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def upsert(self, entry: UsageTimeEntry) -> UsageTimeEntry:
        values = {
            "case_id": entry.case_id,
            "user_id": entry.user_id,
            "month": entry.month,
            "hours": Decimal(str(entry.hours)),
            "note": entry.note,
            "declared_at": entry.declared_at,
        }
        statement = (
            insert(UsageTimeEntryModel)
            .values(**values)
            .on_conflict_do_update(
                constraint="uq_usage_time_entry",
                set_={
                    "hours": values["hours"],
                    "note": values["note"],
                    "declared_at": values["declared_at"],
                },
            )
            .returning(UsageTimeEntryModel.id)
        )
        result = await self._session.execute(statement)
        entry.id = result.scalar_one()
        return entry

    async def get(
        self, case_id: int, user_id: int, month: date
    ) -> UsageTimeEntry | None:
        result = await self._session.execute(
            select(UsageTimeEntryModel).where(
                UsageTimeEntryModel.case_id == case_id,
                UsageTimeEntryModel.user_id == user_id,
                UsageTimeEntryModel.month == month,
            )
        )
        model = result.scalar_one_or_none()
        return None if model is None else _time_entry(model)

    async def list_for_cases(
        self, case_ids: Collection[int] | None
    ) -> list[UsageTimeEntry]:
        query = select(UsageTimeEntryModel).order_by(
            UsageTimeEntryModel.month, UsageTimeEntryModel.id
        )
        if case_ids is not None:
            query = query.where(UsageTimeEntryModel.case_id.in_(list(case_ids)))
        result = await self._session.execute(query)
        return [_time_entry(model) for model in result.scalars().all()]


class SqlUsageCaseLabels(UsageCaseLabels):
    """Names the cases a page of the log is about, in one read."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def labels(self, case_ids: Collection[int]) -> dict[int, UsageCaseLabel]:
        if not case_ids:
            return {}
        result = await self._session.execute(
            select(UsageCaseModel.id, UsageCaseModel.code, UsageCaseModel.name).where(
                UsageCaseModel.id.in_(list(case_ids))
            )
        )
        return {
            case_id: UsageCaseLabel(code=code, name=name)
            for case_id, code, name in result.all()
        }
