"""SQLAlchemy implementation of the AuditLogRepository port."""

from typing import Any, TypeVar

from sqlalchemy import Select, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.sql.elements import ColumnElement

from src.modules.audit_logs.domain.entities.audit_log import AuditLog, AuditLogFilter
from src.modules.audit_logs.domain.repositories.audit_log_repository import (
    AuditLogRepository,
)
from src.modules.audit_logs.infrastructure.database.models.audit_log_model import (
    AuditLogModel,
)

#: Whatever shape of read the criteria are put on — the page, or its tally.
#: Kept as one type so a narrowed count is still counted as an `int`.
ReadT = TypeVar("ReadT", bound=Select[Any])


def to_entity(model: AuditLogModel) -> AuditLog:
    return AuditLog(
        id=model.id,
        action=model.action,
        actor_id=model.actor_id or 0,
        at=model.at,
        target_user_id=model.target_user_id,
        old_value=model.old_value,
        new_value=model.new_value,
        payload=model.payload,
        usage_case_id=model.usage_case_id,
    )


class SqlAuditLogRepository(AuditLogRepository):
    """Persists the audit log."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def add(self, log: AuditLog) -> AuditLog:
        model = AuditLogModel(
            action=log.action,
            actor_id=log.actor_id,
            at=log.at,
            target_user_id=log.target_user_id,
            old_value=log.old_value,
            new_value=log.new_value,
            payload=log.payload,
            usage_case_id=log.usage_case_id,
        )
        self._session.add(model)
        await self._session.flush()
        log.id = model.id
        return log

    @staticmethod
    def _names(user_id: int) -> ColumnElement[bool]:
        """Either side of the line: what they did, or what was done to them."""
        return or_(
            AuditLogModel.actor_id == user_id,
            AuditLogModel.target_user_id == user_id,
        )

    async def list_for_user(
        self, user_id: int, limit: int, offset: int
    ) -> list[AuditLog]:
        result = await self._session.execute(
            select(AuditLogModel)
            .where(self._names(user_id))
            # The id breaks the tie: one gesture that changed several fields
            # wrote several lines at one timestamp, and a page reordering them
            # between two reads would show one of them twice.
            .order_by(AuditLogModel.at.desc(), AuditLogModel.id.desc())
            .limit(limit)
            .offset(offset)
        )
        return [to_entity(model) for model in result.scalars().all()]

    async def count_for_user(self, user_id: int) -> int:
        result = await self._session.execute(
            select(func.count()).select_from(AuditLogModel).where(self._names(user_id))
        )
        return int(result.scalar_one())

    async def list_for_usage_case(
        self, usage_case_id: int, limit: int, offset: int
    ) -> list[AuditLog]:
        result = await self._session.execute(
            select(AuditLogModel)
            .where(AuditLogModel.usage_case_id == usage_case_id)
            .order_by(AuditLogModel.at.desc(), AuditLogModel.id.desc())
            .limit(limit)
            .offset(offset)
        )
        return [to_entity(model) for model in result.scalars().all()]

    async def count_for_usage_case(self, usage_case_id: int) -> int:
        result = await self._session.execute(
            select(func.count())
            .select_from(AuditLogModel)
            .where(AuditLogModel.usage_case_id == usage_case_id)
        )
        return int(result.scalar_one())

    @staticmethod
    def _narrow(query: ReadT, kept: AuditLogFilter | None) -> ReadT:
        """Puts the reader's criteria on a read of the whole register.

        Written once for the page and for the tally: a count narrowed
        differently from the list it counts would say there is more to fetch
        for ever.
        """
        if kept is None:
            return query
        if kept.since is not None:
            query = query.where(AuditLogModel.at >= kept.since)
        if kept.until is not None:
            query = query.where(AuditLogModel.at <= kept.until)
        if kept.actions is not None:
            query = query.where(AuditLogModel.action.in_(list(kept.actions)))
        if kept.actor_id is not None:
            query = query.where(AuditLogModel.actor_id == kept.actor_id)
        return query

    async def list_all(
        self, limit: int, offset: int, kept: AuditLogFilter | None = None
    ) -> list[AuditLog]:
        query = self._narrow(select(AuditLogModel), kept)
        # The same tie-break as one person's page, for the same reason.
        result = await self._session.execute(
            query.order_by(AuditLogModel.at.desc(), AuditLogModel.id.desc())
            .limit(limit)
            .offset(offset)
        )
        return [to_entity(model) for model in result.scalars().all()]

    async def count_all(self, kept: AuditLogFilter | None = None) -> int:
        query = self._narrow(select(func.count()).select_from(AuditLogModel), kept)
        result = await self._session.execute(query)
        return result.scalar_one()
