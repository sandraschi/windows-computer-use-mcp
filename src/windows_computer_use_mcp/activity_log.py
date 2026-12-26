"""Activity log behind the Logs page: tool calls, plus warnings and errors of this server.

Kept in memory only. Tool arguments are never recorded: they can hold typed text such as passwords.
"""

from __future__ import annotations

import csv
import io
import itertools
import json
import logging
import time
from collections import deque
from typing import Any, Literal

from fastapi import APIRouter, Query, Response
from fastmcp.server.middleware import Middleware

MAX_ENTRIES = 2000
_LEVELS = {"DEBUG": 0, "INFO": 1, "WARNING": 2, "ERROR": 3}
_entries: deque[dict[str, Any]] = deque(maxlen=MAX_ENTRIES)
_ids = itertools.count(1)

router = APIRouter(prefix="/api/logs")


def add(level: str, kind: str, detail: str, **meta: Any) -> None:
    _entries.append(
        {
            "id": str(next(_ids)),
            "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "level": level if level in _LEVELS else "ERROR",
            "kind": kind,
            "detail": detail,
            "meta": meta,
        }
    )


class ActivityHandler(logging.Handler):
    """Copies warnings and errors of the server into the activity log."""

    def emit(self, record: logging.LogRecord) -> None:
        add(record.levelname, "server", record.getMessage(), logger=record.name)


class ActivityMiddleware(Middleware):
    """Records every tool call, from MCP clients and from the web pages."""

    async def on_call_tool(self, context, call_next):
        name = context.message.name
        start = time.perf_counter()
        try:
            result = await call_next(context)
        except Exception as e:
            add("ERROR", "tool_call", f"{name} failed: {type(e).__name__}", ms=_ms(start))
            raise
        add("INFO", "tool_call", name, ms=_ms(start))
        return result


def _ms(start: float) -> float:
    return round((time.perf_counter() - start) * 1000, 1)


def _select(level: str, kind: str, search: str, after_id: int, sort: str) -> list[dict[str, Any]]:
    found = [
        e
        for e in _entries
        if int(e["id"]) > after_id
        and _LEVELS[e["level"]] >= _LEVELS.get(level.upper(), 0)
        and kind in ("", e["kind"])
        and search.lower() in e["detail"].lower()
    ]
    return found[::-1] if sort == "desc" else found


@router.get("")
async def get_logs(
    limit: int = Query(50, ge=1, le=MAX_ENTRIES),
    offset: int = Query(0, ge=0),
    level: str = "",
    kind: str = "",
    search: str = "",
    sort: Literal["asc", "desc"] = "desc",
    after_id: int = 0,
) -> dict[str, Any]:
    found = _select(level, kind, search, after_id, sort)
    return {"entries": found[offset : offset + limit], "total": len(found), "limit": limit, "offset": offset}


@router.get("/export")
async def export_logs(
    format: Literal["json", "csv"] = "json", level: str = "", kind: str = "", search: str = ""
) -> Response:
    found = _select(level, kind, search, 0, "desc")
    if format == "json":
        return Response(json.dumps(found, indent=2), media_type="application/json")
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["id", "timestamp", "level", "kind", "detail", "meta"])
    writer.writerows(
        [e["id"], e["timestamp"], e["level"], e["kind"], e["detail"], json.dumps(e["meta"])] for e in found
    )
    return Response(buf.getvalue(), media_type="text/csv")


@router.delete("")
async def clear_logs() -> dict[str, bool]:
    _entries.clear()
    return {"success": True}
