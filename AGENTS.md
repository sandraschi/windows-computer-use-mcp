# windows-computer-use-mcp — Agent Guide

## Quick Reference

22 tools (20 portmanteaus + `approve_automation` + `automation_safety`). All use `operation` enum. Responses are ToolResult `{status, message, data, recovery_tip}`.

**Autonomous:** `automation_mission(run="open Notepad, type hello, save")` — preflights session, decomposes, executes, retries, verifies; pauses for UAC.
**Smart:** `automation_smart(click="the Save button")` — finds element by intent across all windows.
**Macros:** `automation_macro(record=true)` → run tools → `stop()` → `replay()`.
**Watchers:** `automation_watch(start, condition="window_appears", target="Update")`.
**Telemetry:** `automation_system(telemetry)` — query failure patterns per tool.
**Preflight:** `automation_system(preflight)` — run before any mission; `detect_uac` tells UAC apart from lock screen.
**Background input:** `background_click` / `background_type` / `background_key` — PostMessage, no cursor warp (delivery unverifiable, confirm via screenshot/OCR).
**Tables:** `analyze_winapp(extract_table, header_row=true)`; virtual lists via `crawl_scroll`.
**Tray:** `automation_windows(tray_list/tray_click)`.
**Workflows:** `automation_mission(workflow, actions=[...], app="notepad.exe")`.

## Safety
- Read docs/SAFETY.md first
- DANGEROUS: every click/keystroke hits the live desktop — prefer dry-run or a VM sandbox for anything untrusted
- Mutating actions require HITL approval (bypass with WINDOWS_COMPUTER_USE_MCP_BYPASS_HITL=1)
- Per-app allowlist: WINDOWS_COMPUTER_USE_MCP_ALLOWED_APPS=notepad.exe,calc.exe
- Face and keylogger are opt-in (off by default)

## Entry Point
`uv run windows-computer-use-mcp` → `windows_computer_use_mcp.main:main`

## Fleet
- mcp-central-docs for fleet-wide standards
- Pair with virtualization-mcp for sandbox isolation


## Fleet rules: line endings and branches

- Line endings are LF only (UTF-8, no BOM); only `.bat` and `.cmd` keep CRLF. The repo's
  `.gitattributes` (`* text=auto eol=lf`) and `.editorconfig` enforce this; do not remove or
  loosen them. If a tool wrote CRLF, convert your own files back to LF before committing, and
  never commit a whole-file line-ending diff.
- One trunk: work on the default branch. Do not leave `agent/*`, feature or WIP branches behind.
  If a risky change needs isolation, use a short-lived branch or worktree, rebase it onto the
  trunk, merge it and delete it before you finish.
- Before pushing, `git fetch` and rebase onto the remote trunk. Never force-push the trunk.
- Full rules: `mcp-central-docs/templates/agent_kit/AGENTS.md` and
  `mcp-central-docs/standards/GIT_AND_GITHUB.md`.
