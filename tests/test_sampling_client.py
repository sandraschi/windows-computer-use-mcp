"""Sampling tools through a real client with a sampling handler (fleet BUG-118)."""

import json
from unittest.mock import MagicMock, patch

from fastmcp import Client


async def _call(app, tool: str, arguments: dict, reply: str):
    prompts = []

    async def llm(messages, params, context) -> str:
        prompts.append(messages[0].content.text)
        return reply

    async with Client(app, sampling_handler=llm) as client:
        result = await client.call_tool(tool, arguments)
    return result.structured_content, prompts


async def test_mission_plan_uses_the_steps_from_the_llm(app_instance):
    steps = [{"tool": "windows", "params": {"operation": "list"}, "label": "List windows [all]"}]
    out, prompts = await _call(
        app_instance,
        "automation_mission",
        {"request": {"operation": "plan", "goal": "count my windows"}},
        f"Here is the plan:\n{json.dumps(steps)}",
    )
    assert "count my windows" in prompts[0]
    assert out["data"]["steps"] == steps


def _button(handle: int, title: str) -> MagicMock:
    button = MagicMock(handle=handle)
    button.window_text.return_value = title
    button.element_info.control_type = "Button"
    return button


async def _click(app, reply: str):
    window = MagicMock(handle=1)
    window.window_text.return_value = "Editor"
    window.children.return_value = [_button(11, "Save"), _button(12, "Save as")]
    # The desktop and the click are faked: this test must never click on the real screen
    with (
        patch("pywinauto.Desktop") as desktop,
        patch("windows_computer_use_mcp.dispatch.click_element", return_value={}) as click,
    ):
        desktop.return_value.windows.return_value = [window]
        out, prompts = await _call(app, "automation_smart", {"operation": "click", "description": "Save"}, reply)
    assert click.called
    return out, prompts


async def test_smart_click_takes_the_candidate_the_llm_picks(app_instance):
    out, prompts = await _click(app_instance, "1")
    assert "title='Save as'" in prompts[0]
    assert out["data"]["clicked"]["handle"] == 12


async def test_smart_click_takes_the_first_candidate_when_the_llm_says_nothing(app_instance):
    out, prompts = await _click(app_instance, "")
    assert prompts
    assert out["data"]["clicked"]["handle"] == 11
