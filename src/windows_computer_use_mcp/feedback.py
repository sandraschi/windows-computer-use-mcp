"""Post-action feedback check: did the screen actually change after an action?

Reference design: Opensky ``Guard.after`` and Freefall's feedback clock (see
``mcp-central-docs/projects/cua-reports/2026-12-16_desktop-agent-architecture_opensky-freefall.md``).

A probe captures a baseline frame before a mutating action and compares it after.
``changed: False`` means no pixel changed: the caller must not retry and must not
assume the action worked. Disable with ``WINDOWS_COMPUTER_USE_MCP_FEEDBACK=0``.
"""

from __future__ import annotations

import logging
import os
import time
from typing import Any

logger = logging.getLogger(__name__)

ENV_FEEDBACK = "WINDOWS_COMPUTER_USE_MCP_FEEDBACK"
UNVERIFIED_HINT = (
    "No visible change after the action. Inspect the screen before continuing; "
    "do not repeat the action or assume it worked."
)
DEFAULT_DELAY_S = 0.15
DEFAULT_RETRY_DELAY_S = 0.15
DEFAULT_CHANGE_THRESHOLD = 25
CLICK_RADIUS_PX = 200


def feedback_enabled() -> bool:
    """Feedback checks are on by default; an explicit false value turns them off."""
    raw = os.getenv(ENV_FEEDBACK)
    if raw is None or not raw.strip():
        return True
    return raw.strip().lower() not in ("0", "false", "no", "off")


def _capture(
    window_handle: int | None = None,
    region: tuple[int, int, int, int] | None = None,
) -> Any:
    from windows_computer_use_mcp.assert_engine import capture_image

    return capture_image(window_handle=window_handle, region=region)


def _diff_ratio(before: Any, after: Any, change_threshold: int) -> dict[str, Any]:
    from windows_computer_use_mcp.assert_engine import image_diff

    return image_diff(before, after, change_threshold=change_threshold)


def click_region_around(x: int, y: int, radius: int = CLICK_RADIUS_PX) -> tuple[int, int, int, int] | None:
    """Screen region around a click point, clamped to the virtual screen."""
    try:
        from windows_computer_use_mcp.display_utils import virtual_screen_bounds

        left, top, right, bottom = virtual_screen_bounds()
    except Exception as e:
        logger.debug("virtual_screen_bounds unavailable for click region: %s", e)
        return None
    return (
        max(left, x - radius),
        max(top, y - radius),
        min(right, x + radius),
        min(bottom, y + radius),
    )


class FeedbackProbe:
    """Baseline frame taken before a mutating action, compared after it."""

    def __init__(
        self,
        frame: Any,
        *,
        window_handle: int | None = None,
        region: tuple[int, int, int, int] | None = None,
        delay_s: float = DEFAULT_DELAY_S,
        retry_delay_s: float = DEFAULT_RETRY_DELAY_S,
        change_threshold: int = DEFAULT_CHANGE_THRESHOLD,
    ) -> None:
        self._frame = frame
        self._window_handle = window_handle
        self._region = region
        self._delay_s = delay_s
        self._retry_delay_s = retry_delay_s
        self._change_threshold = change_threshold

    @classmethod
    def start(
        cls,
        *,
        window_handle: int | None = None,
        region: tuple[int, int, int, int] | None = None,
        delay_s: float = DEFAULT_DELAY_S,
        retry_delay_s: float = DEFAULT_RETRY_DELAY_S,
        change_threshold: int = DEFAULT_CHANGE_THRESHOLD,
    ) -> FeedbackProbe | None:
        """Capture the baseline; returns None when disabled or capture fails."""
        if not feedback_enabled():
            return None
        try:
            frame = _capture(window_handle, region)
        except Exception as e:
            logger.debug("feedback baseline capture failed: %s", e)
            return None
        return cls(
            frame,
            window_handle=window_handle,
            region=region,
            delay_s=delay_s,
            retry_delay_s=retry_delay_s,
            change_threshold=change_threshold,
        )

    def result(self) -> dict[str, Any]:
        """Compare the screen after the action. One retry catches late paints."""
        try:
            time.sleep(self._delay_s)
            after = _capture(self._window_handle, self._region)
            diff = _diff_ratio(self._frame, after, self._change_threshold)
            samples = 1
            if diff["pixels_changed"] == 0:
                time.sleep(self._retry_delay_s)
                after = _capture(self._window_handle, self._region)
                diff = _diff_ratio(self._frame, after, self._change_threshold)
                samples = 2
            changed = diff["pixels_changed"] > 0
            out: dict[str, Any] = {
                "checked": True,
                "changed": changed,
                "changed_pct": diff["changed_pct"],
                "pixels_changed": diff["pixels_changed"],
                "samples": samples,
            }
            if not changed:
                out["hint"] = UNVERIFIED_HINT
            return out
        except Exception as e:
            logger.debug("feedback check failed: %s", e)
            return {"checked": False, "changed": None, "reason": str(e)}


def attach_feedback(meta: dict[str, Any], probe: FeedbackProbe | None) -> dict[str, Any] | None:
    """Run the probe (if any) and store the result under ``meta['feedback']``.

    Returns the feedback dict, or None when there was no probe.
    """
    if probe is None:
        return None
    feedback = probe.result()
    meta["feedback"] = feedback
    return feedback


def feedback_suffix(feedback: dict[str, Any] | None) -> str:
    """Short message suffix when the action showed no visible change."""
    if feedback and feedback.get("checked") and feedback.get("changed") is False:
        return " - no visible change (unverified)"
    return ""
