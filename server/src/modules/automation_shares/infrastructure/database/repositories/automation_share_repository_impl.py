"""SQLAlchemy implementation of the monthly answers port."""

from datetime import date

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.automation_shares.domain.entities.automation_share import (
    AutomationShare,
)
from src.modules.automation_shares.domain.repositories.automation_share_repository import (
    AutomationShareRepository,
)
from src.modules.automation_shares.infrastructure.database.models.automation_share_model import (
    AutomationShareModel,
)


def to_entity(model: AutomationShareModel) -> AutomationShare:
    return AutomationShare(
        id=model.id,
        user_id=model.user_id,
        month=model.month,
        share=model.share,
        answered_at=model.answered_at,
    )


class SqlAutomationShareRepository(AutomationShareRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get(self, user_id: int, month: date) -> AutomationShare | None:
        result = await self._session.execute(
            select(AutomationShareModel).where(
                AutomationShareModel.user_id == user_id,
                AutomationShareModel.month == month,
            )
        )
        model = result.scalar_one_or_none()
        return None if model is None else to_entity(model)

    async def upsert(self, share: AutomationShare) -> AutomationShare:
        statement = (
            insert(AutomationShareModel)
            .values(
                user_id=share.user_id,
                month=share.month,
                share=share.share,
                answered_at=share.answered_at,
            )
            .on_conflict_do_update(
                constraint="uq_automation_share_month",
                set_={"share": share.share, "answered_at": share.answered_at},
            )
            .returning(AutomationShareModel.id)
        )
        result = await self._session.execute(statement)
        share.id = result.scalar_one()
        return share

    async def list_for_month(self, month: date) -> list[AutomationShare]:
        result = await self._session.execute(
            select(AutomationShareModel)
            .where(AutomationShareModel.month == month)
            .order_by(AutomationShareModel.answered_at)
        )
        return [to_entity(model) for model in result.scalars().all()]
