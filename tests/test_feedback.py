"""Tests for the post-action feedback check (feedback.py)."""

from __future__ import annotations

import pytest
from PIL import Image

from windows_computer_use_mcp import feedback
from windows_computer_use_mcp.feedback import (
    ENV_FEEDBACK,
    UNVERIFIED_HINT,
    FeedbackProbe,
    attach_feedback,
    click_region_around,
    feedback_enabled,
    feedback_suffix,
)


def _black() -> Image.Image:
    return Image.new("RGB", (32, 32), (0, 0, 0))


def _with_white_pixel() -> Image.Image:
    img = Image.new("RGB", (32, 32), (0, 0, 0))
    img.putpixel((5, 5), (255, 255, 255))
    return img


def test_feedback_enabled_default_and_overrides(monkeypatch):
    monkeypatch.delenv(ENV_FEEDBACK, raising=False)
    assert feedback_enabled() is True
    for raw in ("0", "false", "OFF", " no "):
        monkeypatch.setenv(ENV_FEEDBACK, raw)
        assert feedback_enabled() is False
    monkeypatch.setenv(ENV_FEEDBACK, "1")
    assert feedback_enabled() is True


def test_start_returns_none_when_disabled(monkeypatch):
    monkeypatch.setenv(ENV_FEEDBACK, "0")
    assert FeedbackProbe.start() is None


def test_unchanged_screen_is_unverified_after_retry(monkeypatch):
    calls = iter([_black(), _black(), _black()])
    monkeypatch.setattr(feedback, "_capture", lambda *a, **k: next(calls))
    probe = FeedbackProbe.start(delay_s=0, retry_delay_s=0)
    assert probe is not None
    result = probe.result()
    assert result["checked"] is True
    assert result["changed"] is False
    assert result["pixels_changed"] == 0
    assert result["samples"] == 2
    assert result["hint"] == UNVERIFIED_HINT
    assert feedback_suffix(result) == " - no visible change (unverified)"


def test_changed_screen_is_reported_on_first_sample(monkeypatch):
    calls = iter([_black(), _with_white_pixel()])
    monkeypatch.setattr(feedback, "_capture", lambda *a, **k: next(calls))
    probe = FeedbackProbe.start(delay_s=0, retry_delay_s=0)
    assert probe is not None
    result = probe.result()
    assert result["checked"] is True
    assert result["changed"] is True
    assert result["pixels_changed"] == 1
    assert result["samples"] == 1
    assert "hint" not in result
    assert feedback_suffix(result) == ""


def test_late_paint_on_second_sample_counts_as_changed(monkeypatch):
    # baseline black; first after-sample still black; retry sees the paint
    calls = iter([_black(), _black(), _with_white_pixel()])
    monkeypatch.setattr(feedback, "_capture", lambda *a, **k: next(calls))
    probe = FeedbackProbe.start(delay_s=0, retry_delay_s=0)
    assert probe is not None
    result = probe.result()
    assert result["changed"] is True
    assert result["samples"] == 2


def test_capture_failure_at_start_returns_none(monkeypatch):
    def boom(*a, **k):
        raise OSError("no desktop")

    monkeypatch.setattr(feedback, "_capture", boom)
    assert FeedbackProbe.start() is None


def test_capture_failure_after_action_is_unchecked(monkeypatch):
    seq = iter([_black(), OSError("desktop gone")])

    def flaky(*a, **k):
        item = next(seq)
        if isinstance(item, Exception):
            raise item
        return item

    monkeypatch.setattr(feedback, "_capture", flaky)
    probe = FeedbackProbe.start(delay_s=0, retry_delay_s=0)
    assert probe is not None
    result = probe.result()
    assert result["checked"] is False
    assert result["changed"] is None
    assert "reason" in result
    assert feedback_suffix(result) == ""


def test_attach_feedback_stores_result_and_handles_none(monkeypatch):
    monkeypatch.setattr(feedback, "_capture", lambda *a, **k: _black())
    probe = FeedbackProbe.start(delay_s=0, retry_delay_s=0)
    meta: dict = {}
    result = attach_feedback(meta, probe)
    assert result is not None
    assert meta["feedback"]["checked"] is True
    assert attach_feedback(meta, None) is None


def test_click_region_clamps_to_virtual_screen(monkeypatch):
    monkeypatch.setattr(
        "windows_computer_use_mcp.display_utils.virtual_screen_bounds",
        lambda: (0, 0, 1920, 1080),
    )
    assert click_region_around(10, 10, radius=200) == (0, 0, 210, 210)
    assert click_region_around(1900, 1070, radius=200) == (1700, 870, 1920, 1080)


@pytest.mark.parametrize("value", [None, {"checked": False, "changed": None}])
def test_feedback_suffix_ignores_missing_or_unchecked(value):
    assert feedback_suffix(value) == ""
