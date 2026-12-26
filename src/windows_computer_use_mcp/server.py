"""ASGI entry: REST API (`/api/v1/...`) + FastMCP streamable HTTP (`/mcp`).

Uvicorn target: ``windows_computer_use_mcp.server:app``

CLI (uvicorn-based HTTP with full REST API):
    python -m windows_computer_use_mcp.server [--port PORT]

Legacy CLI (pure FastMCP, no REST):
    python -m windows_computer_use_mcp.main --http --port PORT
"""

from __future__ import annotations

import logging
import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from starlette.types import ASGIApp, Receive, Scope, Send

from windows_computer_use_mcp import activity_log
from windows_computer_use_mcp.api import api_router
from windows_computer_use_mcp.app import app as mcp_app
from windows_computer_use_mcp.app import package_version
from windows_computer_use_mcp.request_log import record_request
from windows_computer_use_mcp.request_log import router as request_log_router

# FastMCP HTTP app serves the MCP protocol. path="/" so the parent endpoint
# prefix (/mcp) is the only prefix — never path="/mcp" + a /mcp prefix
# (double-prefix 404 class, BUG-008).
_mcp_http = mcp_app.http_app(path="/")


class _MCPPathAlias:
    """Accept ``/mcp`` as well as ``/mcp/`` (BUG-083 trailing-slash class).

    Starlette's ``Mount("/mcp")`` only matches paths with the trailing slash, so
    a POST to ``/mcp`` - what every client config, installer and the Tauri
    webapp ship - answers ``307 Temporary Redirect``. Clients that do not replay
    the body across the redirect close the connection while the server is still
    reading it, which surfaces as ``ClientDisconnect`` in ``_handle_post_request``
    plus a dead session. Rewriting the bare path keeps one handler for both.
    """

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] == "http" and scope.get("path") == "/mcp":
            scope = dict(scope)
            scope["path"] = "/mcp/"
            scope["raw_path"] = b"/mcp/"
        await self.app(scope, receive, send)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Enter the FastMCP session manager inside the parent lifespan.

    Without this, real HTTP clients get `McpError: Session terminated`
    even though /health is 200 (BUG-038 class). Verified live against
    FastMCP 3.4.4: the composable handle is the Starlette sub-app's
    `lifespan(app)`, NOT `mcp.lifespan(app)` (zero-arg AggregateProvider
    handle on this version — wiring that one crashes startup).
    """
    async with _mcp_http.lifespan(app):
        yield


app = FastAPI(title="windows-computer-use-mcp", version=package_version(), lifespan=lifespan)

_cors_origins = [
    "http://127.0.0.1:10788",
    "http://localhost:10788",
    "http://goliath:10788",
    "http://127.0.0.1:10706",
    "http://localhost:10706",
    "http://goliath:10706",
    "http://tauri.localhost",
    "https://tauri.localhost",
    "tauri://localhost",
]
# Unconditional: Tauri WebView + LAN/Tailscale names must never depend on an
# env flag being set in the launching context.
app.add_middleware(
    CORSMiddleware,
    allow_origins=_cors_origins,
    allow_origin_regex=r"https?://(tauri\.localhost|localhost|127\.0\.0\.1|goliath)(:\d+)?",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# REST API router - serves /api/v1/health, /api/v1/diagnostics, etc.
app.include_router(api_router)
app.include_router(request_log_router)
app.include_router(activity_log.router)
mcp_app.add_middleware(activity_log.ActivityMiddleware())
logging.getLogger("windows_computer_use_mcp").addHandler(activity_log.ActivityHandler(logging.WARNING))
app.middleware("http")(record_request)

# FastMCP streamable HTTP endpoint - serves MCP protocol on /mcp and /mcp/.
# The mount provides the prefix; _MCPPathAlias makes the bare "/mcp" spelling
# (all shipped client configs) route without a 307 that breaks POST bodies.
app.mount("/mcp", _mcp_http)
app.add_middleware(_MCPPathAlias)


def main() -> None:
    """Start the FastAPI ASGI server with uvicorn (REST + MCP on /mcp)."""
    import uvicorn

    port = int(os.environ.get("MCP_PORT", os.environ.get("PORT", "10789")))
    host = os.environ.get("MCP_HOST", os.environ.get("HOST", "127.0.0.1"))
    uvicorn.run(app, host=host, port=port, log_level="info")


if __name__ == "__main__":
    main()
