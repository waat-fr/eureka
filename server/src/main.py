"""Entry point of the API."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.common.body_limit import BodySizeLimit
from src.common.exception_handlers import register_domain_exception_handlers
from src.core.config import get_settings
from src.mcp.server import ToolServer
from src.modules.api_keys.presentation.api.routes.api_key_router import (
    router as api_key_router,
)
from src.modules.audit_logs.presentation.api.routes.audit_log_router import (
    router as audit_log_router,
)
from src.modules.auth.presentation.routes.local_auth_router import (
    router as local_auth_router,
)
from src.modules.automation_shares.presentation.api.routes.automation_share_router import (
    router as automation_share_router,
)
from src.modules.usages.presentation.api.routes.usage_router import (
    router as usage_router,
)
from src.modules.users.presentation.api.routes.user_router import router as user_router

settings = get_settings()

#: The tools the champions reach from a terminal client. One server, started once.
tools = ToolServer()


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """The MCP session manager, up for as long as the API answers.

    A `mount` does not run the lifespan of what it mounts, so the API adopts it.
    """
    async with tools.lifespan(app):
        yield


app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    openapi_url=f"{settings.api_prefix}/openapi.json",
    docs_url=f"{settings.api_prefix}/docs" if settings.debug else None,
    lifespan=lifespan,
)

# Declared before CORS, which in Starlette puts it *inside* it: a body too
# heavy is turned away before any router or any dependency has seen it, and
# the 413 still goes out with the CORS headers on it.
app.add_middleware(BodySizeLimit, max_bytes=settings.max_request_bytes)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

register_domain_exception_handlers(app)

for module_router in (
    local_auth_router,
    user_router,
    api_key_router,
    audit_log_router,
    usage_router,
    automation_share_router,
):
    app.include_router(module_router, prefix=settings.api_prefix)

# The tools, at `/mcp`: the same use cases the routers reach, answered to a
# terminal client rather than to a screen. Mounted last, so that nothing of
# `/api/v1` can be shadowed by it.
tools.attach(app)


@app.get(f"{settings.api_prefix}/health", tags=["health"], operation_id="health")
async def health() -> dict[str, str]:
    """Checks that the API answers."""
    return {"status": "ok", "environment": settings.environment}
