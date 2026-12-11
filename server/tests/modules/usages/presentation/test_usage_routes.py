"""The routes of the use cases, over in-memory repositories."""

from collections.abc import AsyncIterator
from datetime import timedelta

import pytest
from httpx import ASGITransport, AsyncClient

from src.core.database import get_db
from src.main import app
from src.modules.api_keys.application.use_cases.authenticate_api_key import (
    AuthenticateApiKeyUseCase,
)
from src.modules.api_keys.application.use_cases.check_rate_limit import (
    CheckRateLimitUseCase,
)
from src.modules.api_keys.domain.entities.api_key import ApiKey, ApiKeyScope
from src.modules.api_keys.domain.services import key_material
from src.modules.api_keys.domain.services.rate_limit import RateLimit
from src.modules.api_keys.infrastructure.rate_limit.in_memory_rate_limit_store import (
    InMemoryRateLimitStore,
)
from src.modules.api_keys.presentation.dependencies import (
    get_authenticate_api_key_use_case,
    get_check_rate_limit_use_case,
    teammate_or_machine,
)
from src.modules.auth.presentation.dependencies import get_current_user
from src.modules.usages.presentation import dependencies as wiring
from src.modules.users.domain.entities.user import User
from tests.modules.usages.application.world import CHAMPION, OTHER, SUPER, World

URL = "/api/v1/usages"

SHEET = {
    "kind": "need",
    "pole": "tertiary",
    "entry": {
        "description": "On recopie les prix à la main. Trois heures par BPU.",
        "frequency": 2,
        "duration": 3,
        "who": 1,
        "sensitive_data": "yes",
    },
}

TARGET = {
    "name": "Chargés d'affaires",
    "people": 6,
    "frequency": 8,
    "period": "month",
    "per_person": False,
    "minutes_before": 180,
    "minutes_after": 45,
    "completion_rate": 0.85,
    "confidence": "estimated",
    "expected_frequency": 10,
    "expected_minutes_saved": 150,
}


class NoCommitSession:
    async def commit(self) -> None: ...


class Client:
    """An HTTP client, the world behind it, and whoever stands at the door."""

    def __init__(self, http: AsyncClient, world: World) -> None:
        self.http = http
        self.world = world
        self.keys = world.keys

    def signed_in_as(self, user: User) -> "Client":
        app.dependency_overrides[get_current_user] = lambda: user
        app.dependency_overrides[teammate_or_machine] = lambda: user
        return self

    def a_machine(self) -> "Client":
        app.dependency_overrides.pop(get_current_user, None)
        app.dependency_overrides[teammate_or_machine] = lambda: None
        return self

    async def a_key(self, *scopes: ApiKeyScope) -> dict[str, str]:
        public_id, secret, token = key_material.generate()
        await self.keys.add(
            ApiKey(
                id=None,
                name="Skill BPU",
                public_id=public_id,
                secret_hash=key_material.hash_secret(secret),
                owner_id=CHAMPION.id or 0,
                created_by=SUPER.id or 0,
                scopes=list(scopes),
            )
        )
        return {"Authorization": f"Bearer {token}"}


@pytest.fixture
async def client() -> AsyncIterator[Client]:
    world = World()
    providers = {
        wiring.get_list_usage_cases_use_case: world.listing,
        wiring.get_usage_case_use_case: world.reading,
        wiring.get_file_usage_case_use_case: world.filing,
        wiring.get_update_usage_case_use_case: world.updating,
        wiring.get_change_usage_status_use_case: world.moving,
        wiring.get_replace_usage_targets_use_case: world.targeting,
        wiring.get_declare_usage_time_use_case: world.declaring,
        wiring.get_list_usage_time_use_case: world.time_listing,
        wiring.get_record_usage_execution_use_case: world.recording,
        wiring.get_usage_case_audit_log_use_case: world.journal,
        wiring.get_mint_usage_case_key_use_case: world.minting,
        wiring.get_list_usage_case_keys_use_case: world.key_listing,
    }
    for provider, build in providers.items():
        app.dependency_overrides[provider] = build
    app.dependency_overrides[get_db] = lambda: NoCommitSession()
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as http:
        wrapped = Client(http, world)
        app.dependency_overrides[get_authenticate_api_key_use_case] = (
            lambda: AuthenticateApiKeyUseCase(keys=wrapped.keys, users=world.users)
        )
        app.dependency_overrides[get_check_rate_limit_use_case] = (
            lambda: CheckRateLimitUseCase(
                store=InMemoryRateLimitStore(),
                limit=RateLimit(allowance=50, window=timedelta(minutes=1)),
            )
        )
        yield wrapped
    app.dependency_overrides.clear()


async def a_case(client: Client) -> str:
    client.signed_in_as(CHAMPION)
    response = await client.http.post(URL, json=SHEET)
    assert response.status_code == 201, response.text
    return str(response.json()["code"])


async def test_a_champion_files_a_sheet_and_reads_it_whole(client: Client) -> None:
    code = await a_case(client)
    body = (await client.http.get(f"{URL}/{code}")).json()
    assert body["status"] == "need"
    assert body["name"] == "On recopie les prix à la main"
    assert body["champion"]["display_name"] == "Champion Tertiaire"
    assert body["qualification"]["quality_stake"] is False
    assert body["checkpoint"]["answers"] == {
        "data_allowed": None,
        "person": None,
        "destination": None,
        "review": None,
        "volume": None,
        "external_content": None,
    }
    assert body["executions_by_month"] == {}
    assert body["time_spent_hours"] == 0


async def test_a_sheet_filed_without_its_ranges_keeps_them_unanswered(
    client: Client,
) -> None:
    entry = {
        "description": "On recopie les prix à la main.",
        "sensitive_data": "unknown",
    }
    client.signed_in_as(CHAMPION)
    response = await client.http.post(URL, json={**SHEET, "entry": entry})
    assert response.status_code == 201, response.text
    body = (await client.http.get(f"{URL}/{response.json()['code']}")).json()
    assert body["entry"]["frequency"] is None
    assert body["entry"]["duration"] is None
    assert body["entry"]["who"] is None


async def test_a_champion_does_not_see_another_ones_case(client: Client) -> None:
    code = await a_case(client)
    client.signed_in_as(OTHER)
    assert (await client.http.get(f"{URL}/{code}")).status_code == 404
    assert (await client.http.get(URL)).json() == []


async def test_a_champion_does_not_qualify(client: Client) -> None:
    code = await a_case(client)
    response = await client.http.patch(f"{URL}/{code}", json={"level": "N1"})
    assert response.status_code == 403


async def test_a_case_goes_through_qualification_then_development(
    client: Client,
) -> None:
    code = await a_case(client)
    client.signed_in_as(SUPER)
    for status in ("qualifying", "in_development"):
        moved = await client.http.post(
            f"{URL}/{code}/status", json={"status": status, "reason": "Au point"}
        )
        assert moved.status_code == 200, moved.text
    assert [line["status"] for line in moved.json()["history"]] == [
        "need",
        "qualifying",
        "in_development",
    ]


async def test_the_securing_grid_is_answered_as_s1_1_v1_asks_it(
    client: Client,
) -> None:
    code = await a_case(client)
    client.signed_in_as(SUPER)
    answers = {
        "data_allowed": "yes",
        "person": "no",
        "destination": "commitment",
        "review": "always",
        "volume": "many",
        "external_content": "no",
    }
    patched = await client.http.patch(
        f"{URL}/{code}", json={"checkpoint": {"answers": answers}}
    )
    assert patched.status_code == 200, patched.text
    assert patched.json()["checkpoint"]["answers"] == answers


async def test_an_answer_of_the_old_grid_is_refused(client: Client) -> None:
    code = await a_case(client)
    client.signed_in_as(SUPER)
    refused = await client.http.patch(
        f"{URL}/{code}", json={"checkpoint": {"answers": {"volume": "tens"}}}
    )
    assert refused.status_code == 422


async def test_a_case_moves_without_a_reason(client: Client) -> None:
    code = await a_case(client)
    client.signed_in_as(SUPER)
    moved = await client.http.post(f"{URL}/{code}/status", json={"status": "testing"})
    assert moved.status_code == 200, moved.text
    assert moved.json()["history"][-1]["reason"] == ""


async def test_the_super_champion_edits_the_pole_the_sheet_and_the_notes(
    client: Client,
) -> None:
    code = await a_case(client)
    client.signed_in_as(SUPER)
    entry = {
        "description": "On recopie les prix des BPU.",
        "sensitive_data": "yes",
    }
    patched = await client.http.patch(
        f"{URL}/{code}",
        json={
            "pole": "support",
            "entry": entry,
            "checkpoint": {"notes": "Relu par Lucas"},
        },
    )
    assert patched.status_code == 200, patched.text
    body = patched.json()
    assert body["pole"] == "support"
    assert body["entry"]["description"] == "On recopie les prix des BPU."
    assert body["checkpoint"]["notes"] == "Relu par Lucas"


async def test_the_super_champion_qualifies_tests_and_keeps(client: Client) -> None:
    code = await a_case(client)
    client.signed_in_as(SUPER)
    patched = await client.http.patch(
        f"{URL}/{code}",
        json={"level": "N1", "test": {"business_criterion": "80 % juste"}},
    )
    assert patched.json()["test"]["business_criterion"] == "80 % juste"
    targets = await client.http.put(f"{URL}/{code}/targets", json=[TARGET])
    assert targets.json()["targets"][0]["counter"] is None
    moved = await client.http.post(
        f"{URL}/{code}/status", json={"status": "testing", "reason": "Critère écrit"}
    )
    assert [line["status"] for line in moved.json()["history"]] == ["need", "testing"]

    journal = (await client.http.get(f"{URL}/{code}/audit")).json()
    assert [entry["action"] for entry in journal["entries"]] == [
        "usage.status_change",
        "usage.targets_update",
        "usage.update",
        "usage.update",
        "usage.create",
    ]


async def test_a_champion_declares_time_by_the_quarter(client: Client) -> None:
    code = await a_case(client)
    refused = await client.http.put(
        f"{URL}/{code}/time", json={"month": "2027-03", "hours": 1.1}
    )
    assert refused.status_code == 422
    declared = await client.http.put(
        f"{URL}/{code}/time", json={"month": "2027-03", "hours": 2.5, "note": "Prompt"}
    )
    assert declared.json()["month"] == "2027-03"
    listed = (await client.http.get(f"{URL}/{code}/time")).json()
    assert [(line["user"]["initials"], line["hours"]) for line in listed] == [
        ("CT", 2.5)
    ]
    body = (await client.http.get(f"{URL}/{code}")).json()
    assert body["time_spent_by_month"] == {"2027-03": 2.5}


async def test_a_key_logs_runs_as_its_owner(client: Client) -> None:
    code = await a_case(client)
    headers = await client.a_machine().a_key(ApiKeyScope.USAGES_WRITE)
    response = await client.http.post(
        f"{URL}/{code}/executions",
        json={"count": 3, "occurred_on": "2027-03-04"},
        headers=headers,
    )
    assert response.status_code == 201, response.text
    assert response.json()["source"] == "api_key"
    assert client.world.executions.executions[0].recorded_by_id == CHAMPION.id


async def test_a_key_reads_with_the_read_scope_only(client: Client) -> None:
    await a_case(client)
    machine = client.a_machine()
    writer = await machine.a_key(ApiKeyScope.USAGES_WRITE)
    reader = await machine.a_key(ApiKeyScope.ALL_READ)
    assert (await client.http.get(URL, headers=writer)).status_code == 403
    assert len((await client.http.get(URL, headers=reader)).json()) == 1


async def test_a_champion_does_not_log_runs_by_hand(client: Client) -> None:
    code = await a_case(client)
    response = await client.http.post(f"{URL}/{code}/executions", json={})
    assert response.status_code == 403


async def a_bound_key(client: Client, code: str, **body: str) -> dict[str, str]:
    client.signed_in_as(SUPER)
    await client.http.put(
        f"{URL}/{code}/targets", json=[TARGET, {**TARGET, "name": "BE"}]
    )
    minted = await client.http.post(
        f"{URL}/{code}/keys", json={"name": "Skill BPU", **body}
    )
    assert minted.status_code == 201, minted.text
    client.a_machine()
    return {"Authorization": f"Bearer {minted.json()['token']}"}


async def test_a_manager_mints_and_lists_the_keys_of_a_case(client: Client) -> None:
    code = await a_case(client)
    client.signed_in_as(SUPER)
    await client.http.put(f"{URL}/{code}/targets", json=[TARGET])
    minted = await client.http.post(
        f"{URL}/{code}/keys",
        json={"name": "Skill BPU", "target_name": "chargés d'affaires"},
    )
    key = minted.json()["key"]
    assert key["scopes"] == ["usages:write"]
    assert key["usage_case"]["code"] == code
    assert key["target_name"] == "Chargés d'affaires"
    listed = (await client.http.get(f"{URL}/{code}/keys")).json()
    assert [k["name"] for k in listed] == ["Skill BPU"]
    journal = (await client.http.get(f"{URL}/{code}/audit")).json()
    assert journal["entries"][0]["action"] == "api_key.create"


async def test_a_champion_neither_mints_nor_lists_keys(client: Client) -> None:
    code = await a_case(client)
    assert (await client.http.get(f"{URL}/{code}/keys")).status_code == 403
    response = await client.http.post(f"{URL}/{code}/keys", json={"name": "Skill"})
    assert response.status_code == 403


async def test_a_key_minted_for_an_unknown_target_is_refused(client: Client) -> None:
    code = await a_case(client)
    client.signed_in_as(SUPER)
    response = await client.http.post(
        f"{URL}/{code}/keys", json={"name": "Skill", "target_name": "Inconnus"}
    )
    assert response.status_code == 422


async def test_a_bound_key_writes_for_its_case_and_no_other(client: Client) -> None:
    code = await a_case(client)
    other = await a_case(client)
    headers = await a_bound_key(client, code)
    mine = await client.http.post(f"{URL}/{code}/executions", json={}, headers=headers)
    assert mine.status_code == 201, mine.text
    elsewhere = await client.http.post(
        f"{URL}/{other}/executions", json={}, headers=headers
    )
    assert elsewhere.status_code == 403
    assert "another use case" in elsewhere.json()["detail"]
    client.signed_in_as(SUPER)
    body = (await client.http.get(f"{URL}/{code}")).json()
    assert body["last_execution_on"] is not None


async def test_a_key_bound_to_a_target_writes_for_it_alone(client: Client) -> None:
    code = await a_case(client)
    headers = await a_bound_key(client, code, target_name="BE")
    named = await client.http.post(f"{URL}/{code}/executions", json={}, headers=headers)
    assert named.json()["target_name"] == "BE"
    refused = await client.http.post(
        f"{URL}/{code}/executions",
        json={"target_name": "Chargés d'affaires"},
        headers=headers,
    )
    assert refused.status_code == 403
