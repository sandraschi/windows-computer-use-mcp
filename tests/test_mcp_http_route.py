"""Regression: the MCP endpoint answers POST /mcp directly, never via a 307.

Starlette's ``Mount("/mcp")`` only matches "/mcp/..."; a POST to "/mcp" was
answered ``307 Temporary Redirect`` and clients that do not replay the body
across it died mid-request (``ClientDisconnect`` in the server log, dead
session). Both spellings must return 200 with an ``Mcp-Session-Id``.

Live uvicorn over real TCP, because the failure is a transport-level redirect,
not something ``TestClient`` proves on its own.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import time

import httpx

_PORT = 18098
_INIT = {
    "jsonrpc": "2.0",
    "id": 1,
    "method": "initialize",
    "params": {
        "protocolVersion": "2025-06-18",
        "capabilities": {},
        "clientInfo": {"name": "route-regression", "version": "0"},
    },
}
_HEADERS = {"Accept": "application/json, text/event-stream", "Content-Type": "application/json"}


def test_post_mcp_both_spellings_no_redirect() -> None:
    env = dict(os.environ, MCP_PORT=str(_PORT))
    proc = subprocess.Popen(
        [sys.executable, "-m", "windows_computer_use_mcp.server"],
        cwd=os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    base = f"http://127.0.0.1:{_PORT}"
    try:
        deadline = time.time() + 120
        healthy = False
        while time.time() < deadline:
            try:
                if httpx.get(f"{base}/api/v1/health", timeout=3).status_code == 200:
                    healthy = True
                    break
            except httpx.HTTPError:
                time.sleep(2)
        assert healthy, "backend never became healthy"

        for path in ("/mcp", "/mcp/"):
            r = httpx.post(
                f"{base}{path}",
                content=json.dumps(_INIT),
                headers=_HEADERS,
                timeout=20,
                follow_redirects=False,
            )
            assert r.status_code == 200, f"POST {path} -> {r.status_code} {r.headers.get('location')}"
            assert r.headers.get("mcp-session-id"), f"POST {path} returned no Mcp-Session-Id"
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=15)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait(timeout=10)
