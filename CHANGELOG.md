
# Changelog

All notable changes to Windows Computer Use will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.8.1] - 2026-12-26

### Fixed

- **Desktop app, client registration**: a Cursor or Claude Desktop config that could not be parsed was replaced by one
  holding only this server. It is now left alone with an error, and a valid config is backed up before the change.
  Claude Desktop gets an entry that starts the bundled backend; it ignored the URL entry it got before.
- `web_sota/scripts/install-mcp-clients.ps1` reduced every other server to its `url`, which broke all servers started
  by a command.
- **Desktop app** ends only its own backend, not whatever program holds its port, and stops it completely on exit.
- **Installer** closes the running app before an update (it looked for a wrong program name).
- `/api/v1/diagnostics` reports the port the server really uses.
- The Claude Desktop extension and the bundled backend reported version 0.0.0.
- **Desktop app** starts on a PC without the Visual C++ runtime.
- **Logs and Settings pages** blanked the whole window: both read routes the server does not have. Settings now uses the
  LLM discovery route, and the server got the log API below.

### Added

- `GET /api/v1/request-log`, used by the installer test.
- `/api/logs` (list, export, clear): tool calls, warnings and errors for the Logs page. Kept in memory; tool arguments
  are not recorded.

### Removed

- The MSI package, and the installer step that offered client registration and Tesseract: it looked in the wrong
  folder and never ran. Register clients in the app; `web_sota/scripts/install-tesseract.ps1` installs Tesseract.

## [Unreleased] - 2026-12-23

### Changed

- The installed app's backend port is now 11290 (was 11238, which the fleet registry gave to
  fleet-launcher-mcp). Registered as `pywinauto-mcp-native`. Installed copies keep 11238 until
  a new installer is built.

### Fixed

- `automation_mission` never used the client's LLM to plan and always took the built-in steps, and `automation_smart`
  never asked it which of several matches to click: the prompt went out as a dict, which FastMCP 3 rejects, and
  `automation_smart` built its own empty context (fleet BUG-118).
- The desktop shell passed only `WINDOWS_COMPUTER_USE_MCP_PORT`, which `run_server.py` does not
  read, so the bundled backend started in stdio mode. It now also passes `MCP_PORT` and `MCP_HOST`.
- The app and the installer registered the dev port 10789 in Cursor and Claude Desktop. They now
  register the app's own port.

## [Unreleased] - 2026-12-16 post-action feedback check

### Added

- **Post-action feedback check** (`windows_computer_use_mcp/feedback.py`): a
  `FeedbackProbe` captures a frame before a mutating action and compares it after
  (one retry after 150 ms for late paints). `changed: false` means no pixel moved:
  the result carries `data.feedback` (`checked`, `changed`, `changed_pct`,
  `pixels_changed`, `samples`, `hint`) and the message says "no visible change
  (unverified)". Callers should inspect the screen, not retry blindly. Disable with
  `WINDOWS_COMPUTER_USE_MCP_FEEDBACK=0`.
- Wired into `automation_mouse` click/double_click/right_click (region around the
  click, clamped to the virtual screen), `automation_keyboard`
  type/press/hotkey/hold (full screen) and snapshot `automation_elements`
  click/double_click/right_click (window frame).
- `tests/test_feedback.py` (11 tests: enabled/disabled, unchanged + retry, changed,
  late paint, capture failures, attach helper, click-region clamping).

## [Unreleased] - pass-2 score-lift 2026-10-10

### Fixed

- **Tool docstrings (H5/H6)** - ## Return Format + ## Examples in 20/20 tool
  files (22/22 live tools incl. app.py).
- **Tool annotations (M9)** - annotations= on all live tools via shared
  tools/_annotations.py (real MCP hint keys).
- **Import cycle (found this pass)** - app.py no longer imports the tools
  package (it silently cut registration to ~2 tools); hints inline instead.
- **Coverage gate (H9)** - 20.4% -> 37.5%; --cov-fail-under=30 now passes
  (13 new hardware-free tests).

### Added

- **Claude plugin (M5)** - .claude-plugin/plugin.json + hooks/hooks.json.
- **Onboarding (H12)** - docs/ONBOARDING.md + Dashboard red cue
  (data-testid="onboarding-cue") + declared MOCK-until-onboarded UI.
- **LLM glom-on UI (H11-FE)** - Settings auto-detect panel
  (/api/v1/llm/discover) + global store/llm.ts.

## [0.8.0] - 2026-10-10

### Fixed (assfix 2026-10-10)

- **Silent swallows** - removed S110/S112/E722 blanket ignores; all 55 live
  `try/except-pass/continue` sites now log (`debug` for loop probes,
  `warning` in API paths). `tools/archived/*` keeps a scoped ignore (frozen dead code).
- **MCPB `${PWD}`** - root `manifest.json` uses `${__dirname}` (Claude Desktop
  never expanded `${PWD}`; bundles failed on real installs).
- **HTTP lifespan** - parent FastAPI enters `_mcp_http.lifespan(app)`; real
  clients no longer get `Session terminated` while `/health` is 200.
  Verified live: POST /mcp initialize + tools/list (20 tools) over a session.
- **CORS regex unconditional** - Tauri/LAN origins no longer gated on an env flag.
- **Single MCP mount** - `/mcp` only (dropped the `/` catch-all).
- **Launcher** - `start.ps1 -BackendOnly` (zombie-port clear, TCP readiness poll
  on `/api/v1/health`, absolute uv path); proven live with exit 0.
- **Pydantic v2** - `.dict()` to `.model_dump()` (security_endpoints, tools/utils).
- **Versions single-sourced** - health/diagnostics/FastAPI title read the
  package version (`app.package_version()`); glama.json bumped to 0.8.0 (20 tools).

### Added (assfix 2026-10-10)

- `POST /api/v1/shutdown` (orderly NSSM restart; proven live: 200 + exit),
  `GET /api/v1/capabilities`, `GET /api/v1/skills` (real SKILL.md content),
  `GET /api/v1/llm/discover` (Ollama/LM Studio probe + GPU flag),
  `GET /api/v1/llm/onboarding`, `POST /api/v1/llm/chat/stream` (SSE passthrough).
- `docs/CONFIGURATION.md`, `docs/TROUBLESHOOTING.md`, `tests/test_meta_endpoints.py` (8 tests).
- `just serve` recipe; `## Session Context` in `.cursorrules`; tracked
  `pywinauto-mcp-backend.spec`; removed 12 tracked `*.bak-*` dross files.

### Added

- **Resource hardening (BUG-071)** - server defends itself against host saturation: rotating server log (10 MB x 5, replacing the unbounded file that once reached 3.4 GB), max 2 concurrent missions (`windows_computer_use_mcp_MAX_CONCURRENT_MISSIONS`, extra callers get clean `blocked`), watcher caps (max 8 running, 0.5 s min poll interval, 3600 s max lifetime; all env-overridable), host CPU/RAM snapshot plus watcher census in `GET /api/v1/safety/status`. New `tests/test_resource_guards.py` (6 tests). See `docs/SAFETY.md` section 7.
- **Multi-monitor coordinate support** — `display_utils.py` provides monitor enumeration, per-monitor DPI, coordinate translation. `monitor_index` field on `automation_mouse`, `automation_visual`, and `automation_windows` resolves coordinates relative to any display. Window listing/rect/state all return which monitor the window is on.
- **App-specific automation profiles** — YAML-based profiles define window detection, semantic shortcuts, element selectors, and launch commands for apps. Built-in profiles for Notepad and Paint. New `automation_shortcut` operations: `profile_list`, `profile_detect`, `profile_shortcut`.
- **Computer vision module** — `computer_vision.py` provides multi-scale template matching (find_template_multi_scale), rotation-invariant ORB feature matching (find_template_feature_match), and screen region description (describe_region for agent vision loops). New `automation_visual` operations: `find_image_multi_scale`, `find_image_feature_match`, `describe_region`.
- **Self-improving telemetry** — `telemetry.py` extended with `analyze_failures` (clusters failures by tool/op/error with improvement suggestions), `generate_issue_draft` (auto-creates GitHub issue from top clusters), and `weekly_report` (summary + suggestions). New `automation_system` operations: `analyze_failures`, `issue_draft`, `weekly_report`.
- **Voice control integration** — `voice_control.py` connects to speech-mcp for STT. `parse_command` maps natural language ("click Save", "type hello", "screenshot") to tool calls. Background `VoiceListener` thread for tray app. New `automation_system` operations: `voice_listen`, `voice_status`.
- **Windows Media OCR as default** — auto-probes WinRT OCR first, falls back to Tesseract. Zero-install on Windows 10/11. Env var `WINDOWS_COMPUTER_USE_MCP_OCR_PROVIDER=tesseract|windowsmedia|auto`.
- **Screen recording** — `automation_visual(record, duration=10, fps=10)` captures screen to MP4 via ffmpeg. `record_to_gif` produces animated GIF. Pipes frames directly to ffmpeg, no intermediate files.
- **Session replay to video** — `automation_macro(replay, record_video=True)` records screen during macro replay via ffmpeg pipe.
- **Mission presets** — `presets/*.json` files loaded by `automation_mission(run_preset="notepad_demo")`. Uses same retry/verify/self-heal pipeline as goal-based missions.
- **YAML/JSON portable workflow runner** — `scripts/run-workflow.py` executes any JSON or YAML workflow file using the same `_run_steps` engine. `just run-workflow <file>` recipe.
- **CUA-NSIS full certification** — 12 phases all pass: kill → install → launch → health → window → screenshot → diagnostics → uninstall → cert. Config in `scripts/cua-nsis-config.json`.
- **HITL clarity** — blocked actions now return `status="error"` with clear `"Blocked by HITL safety setting"` message instead of ambiguous `"clarification_needed"`.
- **System tray controller polish** — tool count in status line, recording indicator (red R icon), saved macro list with one-click replay, startup health notification, 5-second polling.
- **`docs/ROADMAP.md`** — 14-item improvement plan across short/medium/long term, including Kimi K2.7 Code model notes and Chinese open-weight model table.
- **`docs/ocr.md`** — covers both OCR providers, setup, limitations, competition table, future roadmap.
- **`winrt-*` extras** — `[windowsmediaocr]` optional dependency group for Windows Media OCR.

### Changed

- OCR default switched from Tesseract to auto-probe (Windows Media OCR → Tesseract fallback).
- Demo rewritten: types text character-by-character into Notepad (visible typing), then OCR reads it back and pastes result below. Includes bold/italic formatting demo.
- Tray app now shows `R` icon during recording, lists saved macros from `~/.windows-computer-use-mcp/macros/`.
- Mission engine decomposed: `_run_steps()` extracted as shared executor so both goal-based and preset-based missions use the same pipeline.
- HITL status changed from `"clarification_needed"` to `"error"` — agents were ignoring the soft status. Hard error with recovery instruction is actionable.

### Fixed

- **`fleet-start.config.ps1` `Backend.Kind` was `'uvicorn'`, backend is NSSM, under a different name than `Name`**: the real service is `mcp-pywinauto-mcp`, not `pywinauto-mcp`, so this needed both `Kind='nssm'` and an explicit `NssmService` override (`Start-FleetNssmWebapp` falls back to `Name` only when `NssmService` isn't set, which would look for a service that doesn't exist). Without the fix, a perfectly healthy NSSM-held port got reported as blocked and the launcher exited 1 — an instacrash on plain double-click even though the service was fine. While verifying the fix, separately found `/api/v1/health` returns a real 404 even though the app is up and the path matches what `health.py`'s own route listing declares — looks like a router-mounting issue in `server.py`'s FastAPI app (the console-script entry point NSSM was launching, `windows-computer-use-mcp` → `main.py:main()`, is a *different, legacy* entry point with no REST layer at all — `--http --port` there just configures FastMCP's own transport, not the FastAPI app in `server.py`). NSSM now launches `python -m windows_computer_use_mcp.server` instead, with `PORT` set explicitly. Same `Backend.Kind` bug found and fixed across `discord-mcp`, `email-mcp`, `tvtropes-mcp` the same day.

## [0.7.0] — 2026-06-15

### Added

- **Phase 1: Autonomous mission engine** — `automation_mission(run=...)` decomposes natural-language goals via LLM sampling, executes each step with retry + outcome verification, returns per-step pass/fail with evidence.
- **Phase 1: Outcome verification** — `automation_elements(click, verify=True)` and `(set_text, verify=True)` check post-conditions (text appeared, element state changed) inline. Verification failure returns `status=blocked` with detail.
- **Phase 1: Unified retry policy** — `RetryPolicy` with strategy chain: refocus → wait_stable → fallback_selector → escalate. Each strategy gets exponential backoff. Replaces ad-hoc retry logic.
- **Phase 2: Adaptive element location** — when element not found by title, cascades through auto_id → control_id → class+type → OCR region scan.
- **Phase 2: Telemetry store** — SQLite-backed action log at `~/.windows-computer-use-mcp/telemetry.db`. Every element interaction logged with tool, strategy, success, duration. Query with `automation_system(telemetry=True)`.
- **Phase 3: Macro recording** — `automation_macro(record)` → run tools → `stop()` → `replay()` / `replay_with_verify()`. Saved as JSONL in `~/.cua-mcp/macros/`.
- **Phase 3: Multi-app workflow** — `automation_mission(workflow=True, app="notepad.exe", actions=[...])`. Chains steps across apps with timeout.
- **Phase 4: Smart discovery** — `automation_smart(discover)` scans all visible windows, identifies apps by class/process signatures. `automation_smart(click="the Save button")` finds elements by intent across all windows with LLM disambiguation.
- **Phase 5: Self-healing missions** — mission engine checks window alive before each step, re-launches app if dead, aborts after 5 consecutive failures.
- **Phase 5: Cross-app data flow** — steps with `store_as` save results to shared context; `$ref:key` in params reads from context.
- **Phase 5: Event-driven watchers** — `automation_watch(start, condition="window_appears")` with background thread polling. Four conditions: window_appears, window_closes, text_appears, element_appears.
- **Phase 6: Telemetry-driven strategy** — mission engine queries `get_best_strategy()` from telemetry before each step, prefers historically successful approach.
- **Phase 6: Agent instructions** — CLAUDE.md, AGENTS.md, SKILL.md all updated with full 18-tool surface and usage patterns.
- **Tesseract auto-install** — `scripts/install-tesseract.ps1` downloads UB-Mannheim Tesseract 5.x silently. Bundled in NSIS installer as optional checkbox. `just install-tesseract` for dev.
- **`just smoke`** — quick smoke test verifying all tools import and register.
- **Playwright e2e tests** — 5 spec files covering dashboard (KPIs, host metrics), navigation (all 10 routes via sidebar), REST API (health, diagnostics, system info, 404), and crawler page (form, reports tab). `just e2e` to run.

### Changed

- **OCR verified working** — Tesseract 5.5 tested with prose, braces, brackets, underscores, backslashes: all read correctly. ASCII art layout causes segmentation issues (isolated symbol groups with large gaps), but all individual characters recognized correctly in normal text.
- Screenshots and OCR results saved to `ocr_scans/ocr_result_<ts>.txt`.
- Demo increases Notepad font 3x before OCR for better readability.
- README slimmed to fleet standard: hero + TOC + 4-method quick-start table + sub-readme nav. Includes cross-ref to browser-mcp.
- `docs/TOOLS.md` rewritten with all 22 tools, phase annotations, and examples.
- `docs/README.md` hub linked to py-stack.md and composing-with-playwright.md.
- `docs/py-stack.md` updated with Tesseract auto-install instructions.
- `docs/composing-with-playwright.md` added — patterns and config for running both MCPs side by side.
- `docs/cua-nsis-certification.md` — documents the 12-phase dogfooding certification flow with config reference and tool mapping.

## [0.6.0] — 2026-06-15

### Added

- **Repo renamed: `pywinauto-mcp` → `windows-computer-use-mcp`** — GitHub redirects old URL, all docs and cross-refs updated across fleet.
- **`docs/py-stack.md`** — dedicated Python dependency breakdown doc.
- **`web_sota/README.md`** — operator UI build/dev guide.
- **`analyze_winapp` tool** — auto-crawl Windows apps: walk UI tree, SOM annotated screenshot, element map with coordinates/types/names, markdown report. Three operations: `crawl` (full tree), `discover` (shortcut probe), `portfolio` (named state captures).
- **`CuaHUD` module** — always-on-top "CUA at work" blinking red overlay with emergency stop button. Used by `analyze_winapp` (all operations) and `global_keylogger` (start/stop). Target window auto-refocused before each action to prevent focus stealers.
- **Crawler webapp page** — new `/crawler` route with three tabs: Start Crawl (target + options form), Reports (history from localStorage), Tree Viewer (collapsible element tree grouped by type + full-screen screenshot modal).
- **Cross-connection docs** — README fleet/siblings table updated with "when to use" guidance vs `autohotkey-mcp`. Both repos now cross-reference each other.

### Changed

- **`get_window_state` / `automation_visual` / `automation_assert`** — fixed "tile cannot extend outside image" error by adding `virtual_screen_bounds()` + `clamp_bbox()` helpers. Window rects extending off-screen are now clamped to the virtual screen bounds before `PIL.ImageGrab.grab()` calls.
- **`global_keylogger`** — shows CUA HUD while active; `status` response includes `hud_active` field.
- **`win32_window.py`** — added `virtual_screen_bounds()`, `clamp_bbox()`, updated `grab_window_image()`.
- **`annotator.py`** — `capture_and_annotate()` clamps bbox + try/except fallback; `_draw_element()` clamps label y-coords to ≥0.
- **`assert_engine.py`** — `capture_image()` clamps bbox before `ImageGrab.grab()`.

## [0.5.4] - 2026-06-08

### Added

- **Tauri desktop 0.5.4**: Production shell on port 10789 with sidecar backend spawn and fleet-standard CORS/API config.

### Changed
- **Documentation (fleet standard):** Root **README** shortened with TOC and sub-readme tables; hero positions the project as a Windows **computer use agent**. Added **docs/ARCHITECTURE.md**, **docs/TOOLS.md**. Refreshed **docs/README.md**, **docs/PRD.md** (CUA tools, v0.5.x), **mcpb/README.md**, **mcpb/manifest.json** (v0.5.4).
- **MCPB build:** `scripts/build-mcpb-package.ps1` syncs `src/windows_computer_use_mcp` into `mcpb/` and packs `dist/windows-computer-use-mcp.mcpb`; **`just mcpb-pack`** recipe added.

### Removed
- **Legacy DXT docs** under `mcpb/`: `DXT_BUILDING_GUIDE.md`, `DXT_PACKAGING_ISSUES.md`, `DXT_README.md` (superseded by MCPB — see `docs/mcpb-packaging/`).

### Fixed
- **Web orchestration (`start.ps1`)**: Root and **`web_sota/start.ps1`** now wait until the API port accepts connections (or **`/api/v1/health`** on pywinauto) before starting Vite, set **`WorkingDirectory`** correctly for the uvicorn child, and resolve **`$RepoRoot`** without overwriting **`$PSScriptRoot`** — avoids Vite proxy **`ECONNREFUSED`** during slow `uv run` / first import. Root script uses **`Join-Path`** for **`web_sota`** so it works when the shell cwd is not the repo root.

## [0.4.2] - 2026-04-10

### Added
- **`win32_mouse` module** (`src/windows_computer_use_mcp/win32_mouse.py`): DPI-aware **`SetCursorPos`** + **`mouse_event`** for pointer injection. **`automation_mouse`** and coordinate-based paths in **`automation_elements`** use this backend instead of PyAutoGUI alone (reliable move / click / drag / scroll on scaled displays). Responses include `input_backend: "win32_mouse"` where applicable.
- **`global_keylogger`** portmanteau tool (opt-in): set **`WINDOWS_COMPUTER_USE_MCP_ENABLE_KEYLOGGER=1`** to register; see **`docs/SAFETY.md` §6**. Shutdown stops the listener; **`gate_invasive_monitoring()`** applies kill-switch / dry-run without burning the mutation rate limiter.
- **Documentation:** **`docs/SAFETY.md`** — dual-use tooling (research / forensics / guardrails) and global keylogger §6; root **README** links.
- **Examples:** `examples/demo_mouse_dance.py`, `examples/demo_notepad_grid.py`, `examples/demo_notepad_typewriter.py`, `examples/demo_notepad_helpers.py`, **`examples/README.md`**. **`just demo`** recipe (justfile) runs the three Python demos in sequence (requires [just](https://github.com/casey/just) on `PATH`).

### Fixed
- **`demo_notepad_grid`:** tile windows with Win32 **`MoveWindow`** (and close via **`PostMessage` `WM_CLOSE`**) so **cmd.exe** consoles position correctly; UIA **`move_window`** was not wrapping those HWNDs.

### Changed
- **Failsafe** for injected pointer ops: upper-left corner only (aligned with PyAutoGUI); **`WINDOWS_COMPUTER_USE_MCP_BYPASS_HITL=1`** disables it for **`win32_mouse`** as for PyAutoGUI.

## [0.4.1] - 2026-04-10

### Added
- **Justfile Demo Orchestration**: Replaced external `.py` scripts for the MS Paint demo with a native PowerShell/CLI orchestration in the `justfile` (`just paint-demo`).
- **HITL Bypass Hardening**: Added `WINDOWS_COMPUTER_USE_MCP_BYPASS_HITL` support to disable `pyautogui.FAILSAFE` at runtime, ensuring reliable automated demos in non-interactive environments.
- **API Alias**: Standardized `automation_windows` to accept `window_handle` as an alias for `handle`, ensuring 100% consistency across all portmanteau tools.
- **Biometrics → `automation_face`:** Web UI calls **`POST /api/v1/tools/call`** for **list / capture & match / delete** when the tool is registered (`web_sota` helper `lib/mcpTools.ts`).
- **REST `GET /api/v1/safety/status`:** Same payload as MCP **`automation_safety("status")`** (webapp biometrics).
- **ASGI composite server:** FastAPI **`/api/v1/*`** (REST) + FastMCP HTTP **`/mcp`** — `windows_computer_use_mcp.server:app` for uvicorn; CORS for `web_sota`.
- **web_sota `/chat` — local LLM:** OpenAI-compatible proxy (`/api/v1/llm/*`) to **Ollama** / **LM Studio** on localhost only (SSRF-safe localhost); model list, **personas**, **prompt refiner**, optional **repo knowledge** from `llm_repo_context.py`. Env: **`PYWINAUTO_LLM_BASE_URL`**.
- **Camera enumeration:** `GET /api/v1/cameras/` probes OpenCV indices; **Biometrics** + **Tools** (`camera_index` for `automation_face`) show a **dropdown when multiple cameras** exist; `localStorage` sync. Env: **`WINDOWS_COMPUTER_USE_MCP_CAMERA_MAX_INDEX`** (default 10).
- **Environment-aware pytest** (aligned with **mcp-central-docs** `testing-environment-aware.md`): `tests/conftest_env.py`, markers (`requires_hardware`, `destructive`, …), **`docs/TESTING.md`** (fleet context), **`[tool.pytest.ini_options]`**; **`tests/test_cameras_api.py`**; real-window class marked for CI skip.
- **Visual Telemetry HUD**: Implemented a high-visibility, "Always-on-Top" overlay for real-time coordinate tracking and input verification, replacing covert logging with a transparent, non-persistent diagnostic tool.
- **Docs:** **`docs/PRD.md`** refreshed (web stack, REST, LLM, testing); **`docs/README.md`** index; **`docs/TESTING.md`**; **`docs/LLM_REPO_CONTEXT.md`** pointer; camera notes in **`docs/SAFETY.md`** §5.

### Changed
- **`web_sota`:** Removed legacy **robotics teleop** (`/control`) and **Unity/3D placeholder** (`/visualizer`). **Biometrics** now has a **live browser webcam preview** (2D pan/zoom/rotate) plus **live safety** from **`/api/v1/safety/status`**. Fleet catalog entry **robotics-mcp** clarified (not this server).
- **`automation_face` is opt-in at runtime:** set **`WINDOWS_COMPUTER_USE_MCP_ENABLE_FACE=1`** and install the **`face`** extra; otherwise the tool is not registered. **`automation_safety(status)`** reports **`face_tool_opt_in`**. Docs: **`docs/SAFETY.md` §5** (wording tightened; no “creepware” framing).
- **README / help:** Marketing tone reduced; **`automation_system("help")`** returns structured docs (version, safety env, prompts, tool list). **`web_sota`** adds **`/help`** page; dashboard badges no longer show fake telemetry.

### Changed (tooling)
- **`automation_system`:** `Literal` aligned with implemented operations (`help` added; removed non-existent `screenshot` / `terminal` entries).

## [0.3.2] - 2026-03-21

### Changed
- **Discovery (Glama / PyPI):** `glama.json` and `pyproject.toml` package description lead with **safety** and **`virtualization-mcp`** for Sandbox/VM isolation; metadata aligned (version **0.3.2**, **FastMCP 3.1+**, `safety_and_isolation` feature block, keywords).
- **README:** Added **Discovery** subsection — stars reflect distribution, not safety; link to fleet isolation server.

## [0.3.1] - 2026-01-25

### Fixed
- **Docstring Refactoring**: Fixed missing blank lines after sections (D413) across all 8 portmanteau tools.
- **SOTA 2026 Alignment**: Standardized documentation to Jan 2026 industrial SOTA patterns.

### Added
- **Formal PRD**: Created `docs/PRD.md` to define project requirements and technical standards.
- **Improved Grounding**: Enhanced tool documentation for better AI agent navigation.

## [0.3.0] - 2025-10-08

### Added
- Comprehensive DXT manifest with 22+ automation tools
- Extensive prompt templates for conversational AI interaction
- GitHub Actions CI/CD pipeline with automated testing
- Issue and pull request templates for better contributions
- Contributing guidelines and development documentation

### Changed
- Reorganized repository structure with dedicated `dxt/` directory
- Updated pywin32 dependency to version 311
- Enhanced package metadata and descriptions

## [0.2.0] - 2025-01-23

### Added
- **Complete DXT Package**: Comprehensive Windows UI automation with face recognition
- **22 Automation Tools**: Window management, element interaction, OCR, mouse/keyboard control
- **Dual Interface Architecture**: MCP tools + REST API with feature parity
- **Face Recognition Security**: Webcam authentication and intruder detection
- **OCR Integration**: Text extraction from windows and images
- **Advanced Element Interaction**: Click, type, hover, and drag operations

### Changed
- Major architecture overhaul with modular plugin system
- Enhanced error handling and retry mechanisms
- Improved configuration management

## [0.1.0] - 2025-07-30

### Added
- Initial Windows Computer Use server implementation
- Basic window management tools
- Face recognition API endpoints
- Security monitoring features
- DXT packaging support

### Changed
- Initial release with core automation functionality

---

## 📊 Version Information

- **Current Version**: 0.4.2
- **Python Support**: 3.10, 3.11, 3.12
- **Platform**: Windows 10/11
- **License**: MIT

## 🔄 Release Process

Releases are automated through GitHub Actions:
1. Push to `master` branch triggers CI
2. Tests run on Windows with multiple Python versions
3. DXT package is built and uploaded as artifact
4. Release creation triggers final package distribution

## 🤝 Contributing to Changelog

When contributing to this project, please:
- Add entries to the "Unreleased" section above
- Use present tense for changes ("Add feature" not "Added feature")
- Group changes under appropriate headings (Added, Changed, Fixed, etc.)
- Reference issue numbers when applicable

---

*For more detailed information about each release, see the [GitHub Releases](https://github.com/yourusername/windows-computer-use-mcp/releases) page.*
