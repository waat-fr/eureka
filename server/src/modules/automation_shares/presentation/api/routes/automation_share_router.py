"""The monthly question: « temps passé sur l'automatisation ».

A champion answers for themselves; the super champion reads everyone's.
"""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.database import get_db
from src.modules.auth.presentation.dependencies import (
    get_contributor,
    get_current_manager,
    get_current_user,
)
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
from src.modules.automation_shares.presentation.api.mappers.automation_share_mapper import (
    to_answer_response,
    to_my_share_response,
    to_report_response,
)
from src.modules.automation_shares.presentation.api.schemas.automation_share_schemas import (
    AnswerAutomationShareRequest,
    AutomationShareAnswerResponse,
    AutomationShareReportResponse,
    MyAutomationShareResponse,
)
from src.modules.automation_shares.presentation.dependencies import (
    get_answer_automation_share_use_case,
    get_automation_share_report_use_case,
    get_my_automation_share_use_case,
)
from src.modules.users.domain.entities.user import User
from src.shared.utils import clock
from src.shared.utils.months import MONTH_PATTERN, first_day, parse_month

router = APIRouter(prefix="/automation-share", tags=["automation-share"])


@router.get(
    "/me", response_model=MyAutomationShareResponse, operation_id="getMyAutomationShare"
)
async def get_my_automation_share(
    user: User = Depends(get_current_user),
    use_case: GetMyAutomationShareUseCase = Depends(get_my_automation_share_use_case),
) -> MyAutomationShareResponse:
    """This month's question, and one's answer to it if one gave it."""
    return to_my_share_response(await use_case.execute(user))


@router.put(
    "/me",
    response_model=AutomationShareAnswerResponse,
    operation_id="answerAutomationShare",
)
async def answer_automation_share(
    payload: AnswerAutomationShareRequest,
    user: User = Depends(get_contributor),
    use_case: AnswerAutomationShareUseCase = Depends(
        get_answer_automation_share_use_case
    ),
    session: AsyncSession = Depends(get_db),
) -> AutomationShareAnswerResponse:
    """Answers for this month, or the one before. Answering again replaces it."""
    assert user.id is not None
    share = await use_case.execute(
        AnswerAutomationShareCommand(
            actor_id=user.id, month=parse_month(payload.month), share=payload.share
        )
    )
    await session.commit()
    return to_answer_response(share)


@router.get(
    "",
    response_model=AutomationShareReportResponse,
    operation_id="getAutomationShareReport",
)
async def get_automation_share_report(
    month: str | None = Query(
        default=None,
        pattern=MONTH_PATTERN,
        description="The month read, YYYY-MM. The current one when left out.",
    ),
    _: User = Depends(get_current_manager),
    use_case: GetAutomationShareReportUseCase = Depends(
        get_automation_share_report_use_case
    ),
) -> AutomationShareReportResponse:
    """Every champion's answer for a month, with the tally."""
    read = first_day(clock.today()) if month is None else parse_month(month)
    return to_report_response(await use_case.execute(read))
