"""From the monthly answers to what a screen reads."""

from src.modules.automation_shares.application.dtos.automation_share_dtos import (
    AutomationShareReport,
    MyAutomationShare,
)
from src.modules.automation_shares.domain.entities.automation_share import (
    SHARES,
    AutomationShare,
)
from src.modules.automation_shares.presentation.api.schemas.automation_share_schemas import (
    AutomationShareAnswerResponse,
    AutomationShareLine,
    AutomationSharePerson,
    AutomationShareReportResponse,
    MyAutomationShareResponse,
)
from src.modules.users.domain.entities.user import User
from src.shared.utils.initials import initials
from src.shared.utils.months import month_key


def to_my_share_response(mine: MyAutomationShare) -> MyAutomationShareResponse:
    return MyAutomationShareResponse(
        month=month_key(mine.month),
        share=mine.share,
        answered_at=mine.answered_at,
        asked=mine.asked,
    )


def to_answer_response(share: AutomationShare) -> AutomationShareAnswerResponse:
    return AutomationShareAnswerResponse(
        month=month_key(share.month), share=share.share, answered_at=share.answered_at
    )


def _person(user: User | None) -> AutomationSharePerson | None:
    if user is None or user.id is None:
        return None
    return AutomationSharePerson(
        id=user.id, display_name=user.label, initials=initials(user.label)
    )


def to_report_response(report: AutomationShareReport) -> AutomationShareReportResponse:
    distribution = {str(share): 0 for share in SHARES}
    for answer in report.answers:
        distribution[str(answer.share.share)] += 1
    return AutomationShareReportResponse(
        month=month_key(report.month),
        champions=report.champions,
        answered=report.answered,
        average=report.average,
        distribution=distribution,
        answers=[
            AutomationShareLine(
                user=_person(answer.user),
                share=answer.share.share,
                answered_at=answer.share.answered_at,
            )
            for answer in report.answers
        ],
    )
