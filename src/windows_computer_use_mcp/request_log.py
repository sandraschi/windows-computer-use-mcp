"""Backend-receipt oracle for the CUA smoke test.

Every HTTP request (except the log endpoint itself and the MCP mount) is
recorded in a ring buffer. ``GET /api/v1/request-log`` returns
``{"count": total_seen, "requests": [last 200]}``; the installer smoke test
compares ``count`` before and after clicking through the webview to prove
the pages' fetches really reach this backend.
"""

from __future__ import annotations

import time
from collections import deque
from typing import Any

from fastapi import APIRouter, Request

LOG_PATH = "/api/v1/request-log"
_entries: deque[dict[str, Any]] = deque(maxlen=200)
_count = 0

router = APIRouter()


async def record_request(request: Request, call_next):
    """FastAPI HTTP middleware: record method, path, status and duration."""
    global _count
    start = time.perf_counter()
    response = await call_next(request)
    path = request.url.path
    if path != LOG_PATH and not path.startswith("/mcp"):
        _count += 1
        _entries.append(
            {
                "ts": time.time(),
                "method": request.method,
                "path": path,
                "status": response.status_code,
                "ms": round((time.perf_counter() - start) * 1000, 1),
            }
        )
    return response


@router.get(LOG_PATH)
async def request_log() -> dict[str, Any]:
    """Total requests seen and the most recent 200."""
    return {"count": _count, "requests": list(_entries)}
