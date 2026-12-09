"""The routes of the monthly question."""

from collections.abc import AsyncIterator

import pytest
from httpx import ASGITransport, AsyncClient

from src.core.database import get_db
from src.main import app
from src.modules.auth.presentation.dependencies import get_current_user
from src.modules.automation_shares.application.use_cases.answer_automation_share import (
    AnswerAutomationShareUseCase,
)
from src.modules.automation_shares.application.use_cases.get_automation_share_report import (
    GetAutomationShareReportUseCase,
)
from src.modules.automation_shares.application.use_cases.get_my_automation_share import (
    GetMyAutomationShareUseCase,
)
from src.modules.automation_shares.presentation.dependencies import (
    get_answer_automation_share_use_case,
    get_automation_share_report_use_case,
    get_my_automation_share_use_case,
)
from src.shared.utils import clock
from src.shared.utils.months import month_key
from tests.helpers.in_memory_repositories import (
    InMemoryAuditLogRepository,
    InMemoryAutomationShareRepository,
    InMemoryUserRepository,
)
from tests.modules.usages.application.world import CHAMPION, OTHER, SUPER

URL = "/api/v1/automation-share"
THIS_MONTH = month_key(clock.today())


class NoCommitSession:
    async def commit(self) -> None: ...


@pytest.fixture
async def http() -> AsyncIterator[AsyncClient]:
    shares = InMemoryAutomationShareRepository()
    users = InMemoryUserRepository([CHAMPION, OTHER, SUPER])
    audit = InMemoryAuditLogRepository()
    app.dependency_overrides[get_db] = lambda: NoCommitSession()
    app.dependency_overrides[get_my_automation_share_use_case] = (
        lambda: GetMyAutomationShareUseCase(shares)
    )
    app.dependency_overrides[get_answer_automation_share_use_case] = (
        lambda: AnswerAutomationShareUseCase(shares, users, audit)
    )
    app.dependency_overrides[get_automation_share_report_use_case] = (
        lambda: GetAutomationShareReportUseCase(shares, users)
    )
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        yield client
    app.dependency_overrides.clear()


async def test_a_champion_is_asked_then_answers(http: AsyncClient) -> None:
    app.dependency_overrides[get_current_user] = lambda: CHAMPION
    before = (await http.get(f"{URL}/me")).json()
    assert before == {
        "month": THIS_MONTH,
        "share": None,
        "answered_at": None,
        "asked": True,
    }
    answered = await http.put(f"{URL}/me", json={"month": THIS_MONTH, "share": 20})
    assert answered.status_code == 200, answered.text
    assert (await http.get(f"{URL}/me")).json()["share"] == 20


async def test_a_share_outside_the_five_is_refused(http: AsyncClient) -> None:
    app.dependency_overrides[get_current_user] = lambda: CHAMPION
    response = await http.put(f"{URL}/me", json={"month": THIS_MONTH, "share": 15})
    assert response.status_code == 422


async def test_a_manager_is_not_asked_and_does_not_answer(http: AsyncClient) -> None:
    app.dependency_overrides[get_current_user] = lambda: SUPER
    assert (await http.get(f"{URL}/me")).json()["asked"] is False
    response = await http.put(f"{URL}/me", json={"month": THIS_MONTH, "share": 10})
    assert response.status_code == 403


async def test_the_super_champion_reads_the_month(http: AsyncClient) -> None:
    app.dependency_overrides[get_current_user] = lambda: CHAMPION
    await http.put(f"{URL}/me", json={"month": THIS_MONTH, "share": 30})
    app.dependency_overrides[get_current_user] = lambda: SUPER
    report = (await http.get(URL, params={"month": THIS_MONTH})).json()
    assert report["champions"] == 2
    assert report["answered"] == 1
    assert report["average"] == 30
    assert report["distribution"] == {"0": 0, "10": 0, "20": 0, "30": 1, "40": 0}
    assert report["answers"][0]["user"]["display_name"] == "Champion Tertiaire"


async def test_a_champion_does_not_read_the_month(http: AsyncClient) -> None:
    app.dependency_overrides[get_current_user] = lambda: CHAMPION
    assert (await http.get(URL)).status_code == 403
