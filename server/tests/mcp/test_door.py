"""The door of the MCP server.

Same keys, same scopes, same bucket as a route — only the way in differs. Two
properties this file exists for:

- **a call without a key never reaches a tool**, not even to be told what the
  tools are;
- **a tool asks for its scope** exactly as a route does, and says which one it
  is short of.
"""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import timedelta
from typing import Any

from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient, Response

from src.mcp.server import ToolServer
from src.mcp.tools import cases as case_tools
from src.mcp.tools import executions as execution_tools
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
    OPENED_SCOPES,
    get_authenticate_api_key_use_case,
    get_check_rate_limit_use_case,
)
from src.modules.usages.presentation.dependencies import get_list_usage_cases_use_case
from src.modules.users.domain.entities.user import Role, User
from tests.helpers.in_memory_repositories import (
    InMemoryApiKeyRepository,
    InMemoryUserRepository,
)

OWNER = User(
    id=1, entra_oid="oid-1", email="a@waat.fr", display_name="A. Ba", role=Role.TEAMMATE
)
GUEST = User(
    id=2, entra_oid="oid-2", email="g@waat.fr", display_name="G. Ue", role=Role.GUEST
)

URL = "/mcp/"
HEADERS = {
    "Accept": "application/json, text/event-stream",
    "Content-Type": "application/json",
}


class NoCase:
    """Stands in for the use case `find_usage_case` reaches through."""

    async def execute(self, *args: object) -> list[object]:
        return []


@asynccontextmanager
async def tool_api(allowance: int = 50) -> AsyncIterator[AsyncClient]:
    """The API with its tools running, and nobody at the door.

    An API of its own rather than `src.main.app`: the session manager runs
    once per instance, so a shared one could not be started by each test.
    """
    server = ToolServer()
    app = FastAPI(lifespan=server.lifespan)
    server.attach(app)

    keys = InMemoryApiKeyRepository()
    users = InMemoryUserRepository([OWNER, GUEST])
    app.dependency_overrides[get_authenticate_api_key_use_case] = (
        lambda: AuthenticateApiKeyUseCase(keys=keys, users=users)
    )
    store = InMemoryRateLimitStore()
    app.dependency_overrides[get_check_rate_limit_use_case] = (
        lambda: CheckRateLimitUseCase(
            store=store,
            limit=RateLimit(allowance=allowance, window=timedelta(minutes=1)),
        )
    )
    app.dependency_overrides[get_list_usage_cases_use_case] = NoCase

    try:
        async with (
            app.router.lifespan_context(app),
            AsyncClient(
                transport=ASGITransport(app=app), base_url="http://test"
            ) as client,
        ):
            client.keys = keys  # type: ignore[attr-defined]
            yield client
    finally:
        app.dependency_overrides.clear()


async def a_key(client: AsyncClient, *scopes: ApiKeyScope, owner: int = 1) -> str:
    public_id, secret, token = key_material.generate()
    await client.keys.add(  # type: ignore[attr-defined]
        ApiKey(
            id=None,
            name="Claude Code de A. Ba",
            public_id=public_id,
            secret_hash=key_material.hash_secret(secret),
            owner_id=owner,
            created_by=1,
            scopes=list(scopes),
        )
    )
    return token


async def rpc(
    client: AsyncClient,
    method: str,
    params: dict[str, Any] | None = None,
    token: str | None = None,
) -> Response:
    headers = dict(HEADERS)
    if token is not None:
        headers["Authorization"] = f"Bearer {token}"
    body: dict[str, Any] = {"jsonrpc": "2.0", "id": 1, "method": method}
    if params is not None:
        body["params"] = params
    return await client.post(URL, json=body, headers=headers)


async def call_tool(
    client: AsyncClient, name: str, arguments: dict[str, Any], token: str | None
) -> Response:
    return await rpc(
        client, "tools/call", {"name": name, "arguments": arguments}, token
    )


def said(response: Response) -> str:
    result = response.json()["result"]
    return "\n".join(block["text"] for block in result["content"])


class TestNobodyGetsInWithoutAKey:
    async def test_a_call_without_a_key_is_refused(self) -> None:
        async with tool_api() as http:
            response = await call_tool(http, "find_usage_case", {"query": "bpu"}, None)
        assert response.status_code == 401

    async def test_the_tools_are_not_even_listed_without_a_key(self) -> None:
        async with tool_api() as http:
            response = await rpc(http, "tools/list")
        assert response.status_code == 401

    async def test_an_unknown_key_is_refused(self) -> None:
        _, _, stranger = key_material.generate()
        async with tool_api() as http:
            response = await call_tool(
                http, "find_usage_case", {"query": "b"}, stranger
            )
        assert response.status_code == 401


class TestAToolAsksForItsScope:
    async def test_a_key_lists_the_five_tools(self) -> None:
        async with tool_api() as http:
            token = await a_key(http, ApiKeyScope.USAGES_READ)
            response = await rpc(http, "tools/list", token=token)
        names = {tool["name"] for tool in response.json()["result"]["tools"]}
        assert names == {
            "find_usage_case",
            "usage_case_brief",
            "usage_figures",
            "record_execution",
            "submit_usage_sheet",
        }

    async def test_a_key_carrying_the_scope_reaches_the_tool(self) -> None:
        async with tool_api() as http:
            token = await a_key(http, ApiKeyScope.USAGES_READ)
            response = await call_tool(http, "find_usage_case", {"query": "bpu"}, token)
        assert "Aucun cas d'usage ne correspond à « bpu »" in said(response)

    async def test_a_key_short_of_the_scope_is_told_which_one(self) -> None:
        async with tool_api() as http:
            token = await a_key(http, ApiKeyScope.AUDIT_READ)
            response = await call_tool(http, "find_usage_case", {"query": "b"}, token)
        assert response.json()["result"]["isError"] is True
        assert "usages:read" in said(response)

    async def test_a_guest_key_writes_nothing(self) -> None:
        async with tool_api() as http:
            token = await a_key(http, ApiKeyScope.USAGES_WRITE, owner=2)
            response = await call_tool(
                http, "record_execution", {"code": "CU-2027-001"}, token
            )
        assert response.json()["result"]["isError"] is True
        assert "sans y écrire" in said(response)

    def test_every_tool_registers_the_scope_it_opens(self) -> None:
        assert case_tools.SCOPE in OPENED_SCOPES
        assert execution_tools.SCOPE in OPENED_SCOPES


class TestTheBucketIsTheSameOne:
    async def test_a_key_that_calls_too_often_is_slowed_down(self) -> None:
        async with tool_api(allowance=1) as http:
            token = await a_key(http, ApiKeyScope.ALL_READ)
            first = await call_tool(http, "find_usage_case", {"query": "w"}, token)
            second = await call_tool(http, "find_usage_case", {"query": "w"}, token)
        assert first.status_code == 200
        assert second.status_code == 429
        assert "Retry-After" in second.headers
