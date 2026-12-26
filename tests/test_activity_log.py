"""The Logs page's API on the shipped server."""

import logging

import pytest
from fastapi.testclient import TestClient

from windows_computer_use_mcp import activity_log
from windows_computer_use_mcp.server import app


@pytest.fixture
def client():
    activity_log._entries.clear()
    return TestClient(app)


def test_empty_log_has_the_fields_the_page_reads(client):
    data = client.get("/api/logs?limit=50&offset=0&sort=desc").json()
    assert data["entries"] == [] and data["total"] == 0


def test_tool_call_is_logged_without_arguments(client):
    client.post("/api/v1/tools/call", json={"name": "no_such_tool", "arguments": {"text": "s3cret"}})
    body = client.get("/api/logs?kind=tool_call").text
    assert "no_such_tool" in body
    assert "s3cret" not in client.get("/api/logs/export").text


def test_filters_tail_and_clear(client):
    logging.getLogger("windows_computer_use_mcp.x").warning("disk full")
    activity_log.add("INFO", "tool_call", "automation_windows")
    assert [e["detail"] for e in client.get("/api/logs?level=WARNING").json()["entries"]] == ["disk full"]
    entries = client.get("/api/logs").json()["entries"]
    assert [e["detail"] for e in entries] == ["automation_windows", "disk full"]
    newer = client.get(f"/api/logs?after_id={entries[1]['id']}").json()["entries"]
    assert [e["detail"] for e in newer] == ["automation_windows"]
    assert client.get("/api/logs/export?format=csv").text.count("\n") == 3
    client.delete("/api/logs")
    assert client.get("/api/logs").json()["total"] == 0
