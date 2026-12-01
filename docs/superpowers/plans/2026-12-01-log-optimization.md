# Logs Optimization Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** One self-sufficient, attributable, grammar-true log line per scan (plus actionable `CONFIG_INVALID`, bounded `COMMAND_OUTPUT`, `pid=`/`SERVER_STARTED`/`APP_CLOSED` lifecycle, and a catalogue with zero dead rows) per issue #268.

**Architecture:** All emission stays in `core/telemetry/events.py` (single source of truth, one helper per event); the scan pipeline threads new values (`trigger`, `skipped`) through `ScanTimer` exactly like `depth`; silent endpoints/routes get wired to their already-designed helpers; Tk-era helpers are deleted with their tests and catalogue rows. One small web change: a validated `trigger` marker on scan request payloads.

**Tech Stack:** Python 3.11+ (stdlib `logging`, ruamel.yaml, pydantic, FastAPI), React/TypeScript (vitest), pytest + ruff + pylint + pyright gates.

**Spec:** `docs/superpowers/specs/2026-12-01-log-optimization-design.md` (this plan argues from the spec; executors read both. Issue: falbany/ProFiles#268.)

## Global Constraints

- Grammar invariant: `HOSTNAME: EVENT_NAME key="value" key=value …`, one line per event; quote only when the value contains a space or `=` (reuse `_quote`).
- Conditional-field precedent: `roots=` (>1), `skipped=` (>0), `trigger=` (≠ `user`) are emitted ONLY when they have something to say; a user-initiated single-root scan keeps §1's shape byte-stable.
- `errors=` is always emitted on `SCAN_COMPLETE` and `SLOW_SCAN` (even `errors=0`).
- Formats: `duration_ms=%.3f`, `rate=%.2f`.
- Scan-line gating (user ruling, refining the issue): the `SCAN_COMPLETE` line is **unconditional** — every scan emits exactly one; `duration_ms`/`rate` are appended **only** when `scan_metrics` is enabled (implemented as `duration_ms: float | None` — `None` omits both fields). `SLOW_SCAN` only fires when timing ran (metrics enabled).
- SLOW_SCAN stays WARNING with `SLOW_SCAN_THRESHOLD_MS = 5000.0` unchanged.
- No log-viewer (web) changes except the `trigger` payload marker (Task 2) — old-format lines already in existing log files must keep rendering (the viewer parses generically; don't touch it).
- PR #269 lands the `depth=` rename; this branch rebases on it or vice-versa — write all shapes with `depth=N`.
- Tests mirror `src/` 1:1 (`tests/AGENTS.md`); reset the global `profiles` logger's handlers in tests that configure it.
- Gates after every task: `uv run ruff format . && uv run ruff check . && uv run pylint src/profiles && uv run pytest -q` (pytest gate ≥85 % coverage built into addopts); pyright on touched Python (`uv run pyright src/profiles/core`); vitest when web is touched (`cd src/profiles/web && npx vitest run`).

## Review Focus

1. **Old-format lines in existing logs** (`recursive=true`, `SCAN_METRICS`, `THEME_SWITCHED`): the viewer must keep rendering them — pin: `tests/server/routes/test_logs.py` fixtures deliberately keep their old shapes, unchanged.
2. **`COMMAND_OUTPUT` at exactly 2000 chars** → NO `truncated=true` (only strictly greater truncates) — pinned in Task 6.
3. **Unknown `trigger` value** in a scan request (stale dist / forged / buggy client) → pydantic 422, server state untouched, no scan line — pinned in Task 2.
4. **ruamel exception without `problem_mark`** (e.g. a non-syntax `YAMLError`) → `config_invalid` must not crash extracting line/col — safe attribute fallback, pinned in Task 3.
5. **Multi-root dedupe is not a skip** — `_register_abs_path`'s `seen_paths` hit returns `False` WITHOUT emitting `SCAN_SKIPPED`; only the two real emit sites count toward `skipped=N` — pinned in Task 4.

---

### Task 1: Merge SCAN_METRICS into SCAN_COMPLETE, UI-coherent order (§1)

**Files:**
- Modify: `src/profiles/core/telemetry/events.py:191-242` (`scan_complete`), `:224-232` (`SLOW_SCAN` tail)
- Modify: `src/profiles/core/processing/scanner.py` — `_run_scan_pipeline`: create the `ScanTimer` UNCONDITIONALLY (drop the `enable_metrics and roots` gate on timer creation; keep the empty-roots guard), pass `metrics=enable_metrics` to `finish`
- Modify: `src/profiles/core/telemetry/metrics.py` — `ScanTimer.finish(self, file_count: int, *, metrics: bool = True)`; `app.py` synthetic call passes `duration_ms=None`
- Modify: `benchmark.py:162` (docstring only)
- Test: `tests/core/telemetry/test_events.py` (scan tests ~212-304), `tests/core/telemetry/test_metrics.py` (~84-85, ~193-224), `tests/core/processing/test_scanner.py` (~559-584)
- Modify: `docs/operations/log-format.md` (§1 rows, example block, "Slowest scans" recipe)

**Interfaces:**
- Produces: `scan_complete(logger, *, directory: str, extension: str, filter_text: str, files: int, depth: int, duration_ms: float | None, errors: int = 0, roots: int = 1) -> None` — ONE unconditional INFO line, no DEBUG branch; `duration_ms=None` omits BOTH `duration_ms` and `rate`.
- Produces: metrics-ON shape `SCAN_COMPLETE dir=<dir>[ roots=N] filter=<f> ext=<e> depth=<d> files=<n> duration_ms=<ms> rate=<r> errors=<err>`; metrics-OFF shape `SCAN_COMPLETE dir=<dir>[ roots=N] filter=<f> ext=<e> depth=<d> files=<n> errors=<err>`; `SLOW_SCAN dir=<dir>[ roots=N] files=<n> duration_ms=<ms> rate=<r> errors=<err>` (only when `duration_ms` is not None and > threshold).
- `ScanTimer.finish(file_count, *, metrics=True)`: passes `duration_ms=metrics.duration_ms if metrics else None` into `scan_complete`.

- [ ] **Step 1: Rewrite the failing assertions first** — in `tests/core/telemetry/test_events.py`, replace the scan-shape tests with: metrics-ON exact shape (`"SCAN_COMPLETE dir=base filter= ext=\"*\" depth=3 files=284 duration_ms=25.657 rate=11082.31 errors=0"`), metrics-OFF shape (`duration_ms=25.657` omitted, line still emitted, ends `files=284 errors=0`), NO `SCAN_METRICS` at any level, multi-root `"SCAN_COMPLETE dir=base roots=2 filter="`, SLOW_SCAN tail order `"SLOW_SCAN dir=base files=750 duration_ms=7500.000 rate=100.00 errors=1"` and NO `SLOW_SCAN` when `duration_ms=None`. In `test_metrics.py`: finish() asserts one `SCAN_COMPLETE` record, no `SCAN_METRICS`; `finish(metrics=False)` asserts no `duration_ms=` on the line; multi-root asserts `roots=2`. In `test_scanner.py` (~559-584): metrics-ON asserts `duration_ms=` in the `SCAN_COMPLETE` record; metrics-OFF asserts exactly one scan record WITHOUT `duration_ms=` (the old "no scan records" expectation flips).
- [ ] **Step 2: Run** `uv run pytest tests/core/telemetry/test_events.py tests/core/telemetry/test_metrics.py tests/core/processing/test_scanner.py -q` → expected FAIL (old shapes still emitted).
- [ ] **Step 3: Implement** — `events.py`: one `logger.info` building the field list conditionally on `duration_ms is None` (rate = `files / (duration_ms/1000) if duration_ms > 0 else 0.0`); delete the `isEnabledFor(DEBUG)` branch; reorder SLOW_SCAN args; SLOW_SCAN only when `duration_ms is not None and duration_ms > SLOW_SCAN_THRESHOLD_MS`. `scanner.py`: unconditional timer (`timer = ScanTimer(roots, depth=log_depth, ...)` whenever `roots`), `timer.finish(len(results), metrics=enable_metrics)` in the `finally`. `metrics.py`: `finish` signature per Interfaces. `app.py` synthetic call: `duration_ms=None`. Update `benchmark.py:162` docstring (merged unconditional INFO line; metrics fields gated).
- [ ] **Step 4: Run** the three test files → PASS.
- [ ] **Step 5: Docs** — `log-format.md`: delete the `SCAN_METRICS` row; update `SCAN_COMPLETE`/`SLOW_SCAN` rows (both shapes; `duration_ms`/`rate` "scan_metrics only"); fix the example block (one line per scan); "Slowest scans" recipe → `grep 'SCAN_COMPLETE' profiles.log | awk -F'duration_ms=' ... | sort -nr | head` (note: metrics-enabled sessions only).
- [ ] **Step 6: Commit** `feat(telemetry): unconditional SCAN_COMPLETE; duration/rate gated by scan_metrics (#268 §1)`.

### Task 2: Scan attribution `trigger=` (§2)

**Files:**
- Modify: `src/profiles/server/routes/scan.py` (`ScanRequest` model ~:100; pass-through at the `scan_and_process_dynamic` call ~:252)
- Modify: `src/profiles/core/processing/scanner.py` (`scan_and_process_dynamic` / `_run_scan_pipeline` signatures)
- Modify: `src/profiles/core/telemetry/metrics.py` (`ScanTimer.__init__`, `.finish`)
- Modify: `src/profiles/core/telemetry/events.py` (`scan_complete`)
- Modify: `src/profiles/web/src/api/client.ts:347-367` (`executeScan`), `src/profiles/web/src/hooks/useScanController.ts:197-258` (params flow; `scheduleDeferredRescan` ~:313 → `auto`), the watch-bump rescan site in `src/profiles/web/src/App.tsx` (~:629 → `watch`), `useAutoRescanTimer.ts` (tick → `auto`), `useBarcodeMode.ts` (scan → `barcode`), `useExternalEvents.ts` (odoc/drag-drop rescans → `auto`)
- Test: `tests/core/telemetry/test_events.py`, `tests/core/processing/test_scanner.py`, `tests/server/routes/test_scan.py`, `src/profiles/web/src/api/client.test.ts`
- Rebuild: `src/profiles/web/dist` (repo practice: committed with the web change)

**Interfaces:**
- Produces: `ScanRequest.trigger: Literal["user","watch","barcode","auto"] = "user"` (pydantic validates; unknown ⇒ 422).
- Produces: `scan_and_process_dynamic(..., trigger: str = "user")` and `_run_scan_pipeline(..., trigger: str = "user")`; `ScanTimer.__init__(..., trigger: str = "user")`; `scan_complete(..., trigger: str = "user")` renders ` trigger=<v>` ONLY when `trigger != "user"`, positioned after the `dir=[ roots=N]` attribution block, before `filter=`.
- Produces (web): `ScanParams.trigger?: "watch" | "barcode" | "auto"` — included in the POST body when present; user scans omit it.

- [ ] **Step 1: Failing tests** — events: `scan_complete(..., trigger="watch")` line contains `" trigger=watch "` between `dir=`-block and `filter=`; default emits no `trigger=`. Scanner/route: pipeline threads `trigger="barcode"` into the line; route test posts `{"trigger": "forensic"}` → 422 and no scan records. Web: `client.test.ts` — `executeScan({..., trigger: "auto"})` sends `trigger:"auto"` in the body; without the field the body has no `trigger` key.
- [ ] **Step 2: Run** those tests → FAIL.
- [ ] **Step 3: Implement** server→core chain (default `"user"` everywhere); web: add the field to `ScanParams`/body; pass `trigger` from the watch-bump effect (`"watch"`), auto-rescan timer tick (`"auto"`), barcode-driven scan (`"barcode"`).
- [ ] **Step 4: Run** pytest + `npx vitest run` → PASS.
- [ ] **Step 5: Rebuild dist** (`cd src/profiles/web && npm run build`) and commit dist with the change.
- [ ] **Step 6: Commit** `feat(telemetry): attribute scan lines with trigger=user|watch|barcode|auto (#268 §2)`.

### Task 3: Actionable CONFIG_INVALID (+ path= on RELOAD/CREATE_FAILED) (§3)

**Files:**
- Modify: `src/profiles/core/telemetry/events.py` (`config_invalid` :176-178, `config_reload_failed` :171-173, `config_create_failed` :181-183)
- Modify: `src/profiles/core/config/reader.py:134-172` (both failure branches)
- Modify: `src/profiles/app.py:237,253`
- Find & modify: the `config_create_failed` call site (`grep -rn "config_create_failed(" src/profiles --include=*.py`)
- Test: `tests/core/telemetry/test_events.py`, `tests/core/config/test_reader_robustness.py`, `tests/test_app.py`

**Interfaces:**
- Produces: `config_invalid(logger, *, path: str, error: str, line: int | None = None, col: int | None = None, field: str | None = None) -> None` → `CONFIG_INVALID path=<p>[ line=N][ col=M][ field="dotted.loc"] error="..."`.
- Produces: `config_reload_failed(logger, *, path: str, error: str)`, `config_create_failed(logger, *, path: str, error: str)` — `path` first, required.
- Line/col: from `exc.problem_mark.line/.column` when present (`+1` for 1-based display), via safe `getattr` fallback — absent marks simply omit the fields (Review Focus 4).
- `field`: pydantic `exc` errors' `loc()` joined with `.`; omit when unavailable. (CommentedMap key→line lookup: stretch goal, skip.)

- [ ] **Step 1: Failing tests** — `test_reader_robustness.py`: a bad-YAML fixture (mapping-values error) asserts `CONFIG_INVALID path=` with `line=12 col=3`-style fields present and NO multi-line record (every record message is single-line); a schema-violation fixture asserts `field="defaults.theme"`-style loc and no `line=`; a non-mark YAMLError (monkeypatched) asserts the event still fires without line/col. `test_events.py`: exact helper shapes for all three events. `test_app.py`: the not-found/exception paths pass `path=` keys (no path inside the quoted error).
- [ ] **Step 2: Run** → FAIL.
- [ ] **Step 3: Implement** — rewrite `reader.py:144-156` to emit `config_invalid(path=str(self._config_path), error=f"{type(e).__name__}: {e}", line=..., col=...)` (keep fallback-to-defaults behavior); the validation branch passes `field=` from the pydantic loc and drops the `(path=…)` suffix from `error`; update `app.py` call sites and the create-failed site.
- [ ] **Step 4: Run** → PASS.
- [ ] **Step 5: Docs** — update the three rows + add a config-error example line in `log-format.md`.
- [ ] **Step 6: Commit** `feat(telemetry): CONFIG_INVALID gains path/line/col/field; sibling config failures gain path (#268 §3)`.

### Task 4: SCAN_SKIPPED → WARNING + skipped=N (§4)

**Files:**
- Modify: `src/profiles/core/telemetry/events.py:250-252` (`scan_skipped` level), `scan_complete` (new `skipped: int = 0`)
- Modify: `src/profiles/core/telemetry/metrics.py` (`ScanTimer.skipped` counter + `record_skip()`; pass into `ScanMetrics`? NO — pass straight from the timer into `scan_complete` in `.finish`)
- Modify: `src/profiles/core/processing/scanner.py` — both emit sites: `_register_abs_path` (~:240, resolve-OSError) gains `on_skip: Callable[[], None] | None = None`; `_scan_and_filter`'s `on_skip` lambda (~:290) and the pipeline wire the counter
- Test: `tests/core/telemetry/test_events.py`, `tests/core/telemetry/test_metrics.py`, `tests/core/processing/test_scanner.py` (+ its `_errors` supplement)

**Interfaces:**
- Produces: `scan_skipped(...)` at WARNING (shape unchanged).
- Produces: `ScanTimer.record_skip() -> None` and `scan_complete(..., skipped: int = 0)` rendering ` skipped=<n>` only when `> 0`, at the very end of the line (after `errors=`).
- Dedupe hits (`seen_paths`) do NOT count (no event exists there) — Review Focus 5.

- [ ] **Step 1: Failing tests** — level: a resolve-OSError skip record is at WARNING; `skipped=3` appears when three skips recorded, absent when zero; a characterizing test that a pure dedupe collision emits no `SCAN_SKIPPED`.
- [ ] **Step 2: Run** → FAIL.
- [ ] **Step 3: Implement** (counter threading per Interfaces; pipeline passes `skipped=timer.skipped`).
- [ ] **Step 4: Run** → PASS.
- [ ] **Step 5: Docs** — `SCAN_SKIPPED` row level → WARNING; `SCAN_COMPLETE` row gains `skipped`.
- [ ] **Step 6: Commit** `feat(telemetry): SCAN_SKIPPED to WARNING and skipped=N on SCAN_COMPLETE (#268 §4)`.

### Task 5: pid= on APP_STARTED (§5)

**Files:**
- Modify: `src/profiles/core/telemetry/events.py:45-59` (`app_started`)
- Modify: `src/profiles/app.py` — hoist the emission to the common `run()` path right after logging is reconfigured (~:280); remove the gated headless emission at `:469`
- Test: `tests/core/telemetry/test_events.py`, `tests/test_app.py`

**Interfaces:**
- Produces: `app_started(logger, *, pid: int, version: str, headless: bool, python_version: str = "", os_name: str = "")` → `APP_STARTED pid=<n> version="..." headless=<b>[ python="..."][ os="..."]` — `pid` first, always present.
- Caller passes `pid=os.getpid()`. Emitted EXACTLY ONCE per process from `run()` — every mode (GUI, server-only, headless with or without file) gets it (builder-check finding: today only headless-with-file does). This emission is the uptime anchor for Task 8's `APP_CLOSED`.

- [ ] **Step 1: Failing tests** — exact line shape with pid first; a mode test asserting GUI, server-only AND headless runs each emit exactly one `APP_STARTED`.
- [ ] **Step 2: Run** → FAIL.
- [ ] **Step 3: Implement** helper + hoisted caller.
- [ ] **Step 4: Run** → PASS. **Step 5: Docs** (row). **Step 6: Commit** `feat(telemetry): APP_STARTED carries pid on every mode (#268 §5)`.

### Task 6: Bounded COMMAND_OUTPUT (§6)

**Files:**
- Modify: `src/profiles/core/telemetry/events.py` (`COMMAND_OUTPUT_MAX_CHARS = 2000` constant; `command_output` :447-456)
- Test: `tests/core/telemetry/test_events.py`

**Interfaces:**
- Produces: `COMMAND_OUTPUT_MAX_CHARS: Final[int] = 2000`; behavior: escape first (existing `\r\n`/`\n` rule), then truncate the ESCAPED string to exactly 2000 chars and append ` truncated=true` (only when truncation happened).

- [ ] **Step 1: Failing tests** — 1999/2000 chars: no flag, full text; 2001 chars: exactly 2000 chars + ` truncated=true`; level rule (INFO/WARNING) unchanged.
- [ ] **Step 2: Run** → FAIL. **Step 3: Implement.** **Step 4: Run** → PASS. **Step 5: Docs** (row). **Step 6: Commit** `feat(telemetry): bound COMMAND_OUTPUT at 2000 chars with truncated=true (#268 §6)`.

### Task 7: Wire the silent features — hash/reveal/open + config reload (§7)

**Files:**
- Modify: `src/profiles/server/routes/actions.py` (`/hash` handler ~:204-232, `/open-folder` handler — both implemented inline at the route; emit there, precedent: `routes/scan.py` calling `events.watch_enabled`)
- Modify: `src/profiles/core/actions.py` (`reveal_in_file_manager` :509, `open_terminal_in_directory` :565 — core functions with `ActionResult`; emit there, consistent with `launch_selected_file`)
- Modify: `src/profiles/server/routes/config.py:389-425` (reload endpoint)
- Test: `tests/server/routes/test_actions.py`, `tests/core/test_actions.py`, `tests/server/routes/test_config_reload.py`

**Interfaces:**
- Consumes: existing helpers `hash_computed`, `file_revealed`, `external_opened`, `config_reloaded`, `config_reload_failed` (current signatures; `hash_verified` is NOT wired — deleted in Task 9).
- Emission points: `/hash` → `hash_computed(algorithm=..., path=..., status="ok", duration_ms=...)` on success, `status="failed", error=...` before the 500; `reveal_in_file_manager` → `file_revealed(path, status)`; `open_folder`/`open_terminal_in_directory` → `external_opened(kind="folder"|"terminal", path, status, reason=/error= when failing)`; reload → `config_reloaded(path=...)` after `state.config = loaded`, `config_reload_failed(path, error)` on the ValueError branch AND on the missing-path degrade branch (error="config file not found").

- [ ] **Step 1: Failing tests** — route/action tests assert the events fire with the exact grammar shapes (ok and failed paths each); reload tests assert success/failure/missing events.
- [ ] **Step 2: Run** → FAIL. **Step 3: Implement** (imports from `profiles.core.telemetry`). **Step 4: Run** → PASS. **Step 5: Commit** `feat(telemetry): hash/reveal/open and config reload emit their designed events (#268 §7)`.

### Task 8: APP_CLOSED + SERVER_STARTED (§7/§9)

**Files:**
- Modify: `src/profiles/app.py` — headless branch `finally` (~:286, emit BEFORE flushing handlers), `_run_server_only` exit (~:340+ tail), `_run_web_gui` exit (after the window run returns)
- Modify: `src/profiles/desktop/lifecycle.py` (`BackgroundServer.start` success point ~:203; rebind must NOT re-emit)
- Test: `tests/test_app.py`, `tests/desktop/test_lifecycle.py`

**Interfaces:**
- Produces: `APP_CLOSED uptime_s=<n>` INFO (`%.0f`), uptime = now − the `APP_STARTED` timestamp captured at app.py:469; emitted exactly once per process, on every mode's exit path.
- Produces: `SERVER_STARTED host="<h>" port=<p>` INFO; emitted once, on the FIRST successful `BackgroundServer.start()` (instance flag, e.g. `self._server_started_announced: bool` — rebind goes through `stop()`+`start()` and must stay silent).

- [ ] **Step 1: Failing tests** — app: each mode's shutdown emits one `APP_CLOSED` with plausible `uptime_s`; lifecycle: first `start()` emits `SERVER_STARTED host= port=`; a `rebind()` emits `BIND_CHANGED` but NOT a second `SERVER_STARTED`.
- [ ] **Step 2: Run** → FAIL. **Step 3: Implement.** **Step 4: Run** → PASS. **Step 5: Docs** (rows). **Step 6: Commit** `feat(telemetry): APP_CLOSED uptime and SERVER_STARTED initial bind (#268 §7/§9)`.

### Task 9: Delete the dead helpers (§7)

**Files:**
- Modify: `src/profiles/core/telemetry/events.py` (delete `theme_switched`, `lang_switched`, `wcag_contrast_faint`, `filter_changed`, `filter_rejected`, `hash_verified`, `log_rotated`; after a grep-verify: `app_restarting`, `app_launched`, `app_gui_failed`)
- Modify: `src/profiles/core/telemetry/__init__.py` (exports)
- Test: `tests/core/telemetry/test_events.py` (delete their tests)
- Modify: `docs/operations/log-format.md` (delete rows)

**Interfaces:**
- Removes: those helpers/exports/rows. Nothing consumes them (Task 7 wired the live ones; `log_rotated`'s event lives via `LOG_ROTATED_MSG` in `core/telemetry/diagnostics.py`).

- [ ] **Step 1: Grep-verify zero callers** — `for fn in theme_switched lang_switched wcag_contrast_faint filter_changed filter_rejected hash_verified log_rotated app_restarting app_launched app_gui_failed; do /usr/bin/grep -rn "\b$fn(" src/profiles --include=*.py | grep -v "telemetry/events.py\|telemetry/__init__.py" ; done` → expected: no output. ANY hit wins over this plan: keep that helper and note it.
- [ ] **Step 2: Delete** helpers + exports + their tests + catalogue rows (`THEME_SWITCHED`, `LANG_SWITCHED`, `WCAG_CONTRAST_FAINT`, `FILTER_CHANGED`, `FILTER_REJECTED`, `HASH_VERIFIED`) + the now-dead recipe `grep 'HASH_VERIFIED.*match=false'` in `log-format.md`.
- [ ] **Step 3: Run** `uv run pytest tests/core/telemetry -q` → PASS; full `uv run pytest -q` → PASS (no hidden consumers).
- [ ] **Step 4: Commit** `refactor(telemetry): delete dead Tk-era event helpers (#268 §7)`.

### Task 10: Grammar sweep — new helpers + convert the raw calls (§8)

**Files:**
- Modify: `src/profiles/core/telemetry/events.py` (add `trace`, `degraded`, `file_exported`, `odoc_capture`)
- Modify: `src/profiles/desktop/appkit_events.py` (10), `src/profiles/core/environment/workflow.py` (6), `src/profiles/core/actions.py` (6: `:254,:288` launch-debug → `trace`; `:394,:402,:436,:444` CSV/image → `file_exported`), `src/profiles/core/config/reader.py` (`:125,:217` → `trace`; `:137` → `degraded`), `src/profiles/desktop/launcher.py` (3 → `trace`/`degraded`), `src/profiles/server/routes/actions.py:340` (→ `degraded`), `src/profiles/core/processing/column_extractor.py:156` (→ `degraded`)
- Test: `tests/core/telemetry/test_events.py` (helper shapes), touched modules' mirrored tests (appkit/workflow/actions/reader/launcher/column_extractor)

**Interfaces:**
- Produces: `trace(logger, *, component: str, message: str) -> None` → `TRACE component="..." msg="..."` at DEBUG (plain messages, no key-value splitting).
- Produces: `degraded(logger, *, component: str, operation: str, error: str) -> None` → `DEGRADED component="..." operation="..." error="..."` at WARNING (exc_info tracebacks are dropped — the error string carries the summary; the crash hook owns real tracebacks).
- Produces: `file_exported(logger, *, kind: str, path: str, status: str, error: str = "") -> None` → `FILE_EXPORTED kind="csv"|"image" path=... status="ok"` INFO / `status="failed" error="..."` ERROR.
- Produces: `odoc_capture(logger, *, stage: str, timeout_s: float = 0.0, count: int = 0) -> None` → `ODOC_CAPTURE stage="armed" timeout_s=5.0` / `stage="done" count=N` INFO (drop the redundant `pid=` — §5 owns it).
- Component values: `"odoc"`, `"workflow"`, `"launch"`, `"config"`, `"webview"`, `"barcode"`, `"columns"`.

- [ ] **Step 1: Failing tests** — one exact-shape test per new helper (level + field order), plus one converted-site test per file (e.g. workflow's notify trace → `TRACE component="workflow" ...`).
- [ ] **Step 2: Run** → FAIL. **Step 3: Implement** helpers, then convert all 27 sites (re-grep first: `/usr/bin/grep -rn "logger\.\(info\|warning\|error\|debug\)" src/profiles --include=*.py | grep -v "telemetry/"` — every remaining hit must be grammar-shaped by the end of this task; `telemetry/diagnostics.py`'s own handler-internal logging is exempt).
- [ ] **Step 4: Run** full pytest → PASS. **Step 5: Docs** (4 new rows). **Step 6: Commit** `refactor(telemetry): route raw logger calls through the events grammar (#268 §8)`.

### Task 11: ua= cap + AGENTS.md guard (§8)

**Files:**
- Modify: `src/profiles/core/telemetry/events.py` (`web_client` :83-88, `web_client_reconnected` :91-93 — cap `user_agent` at 80 chars before quoting)
- Modify: `AGENTS.md` (pre-commit checklist: "No raw multi-line logging outside the events layer")
- Test: `tests/core/telemetry/test_events.py`

**Interfaces:**
- Produces: `ua=` value truncated to 80 chars (no marker needed).

- [ ] **Step 1: Failing test** (an 120-char UA → 80 in the record). **Step 2: Run** → FAIL. **Step 3: Implement** + AGENTS.md line. **Step 4: Run** → PASS. **Step 5: Commit** `feat(telemetry): cap WEB_CLIENT ua at 80 chars; AGENTS.md grammar guard (#268 §8)`.

### Task 12: Docs full pass + all gates (§all)

**Files:**
- Modify: `docs/operations/log-format.md` (final catalogue: all §rows updated — `SERVER_STARTED`, `APP_CLOSED` live again, `DEGRADED`, `TRACE`, `FILE_EXPORTED`, `ODOC_CAPTURE`, `CONFIG_RELOAD_FAILED`/`CONFIG_CREATE_FAILED` `path=`, `WEB_CLIENT` `ua` cap; deleted rows gone; example block rebuilt end-to-end from a real session; every recipe re-run mentally against the example block)
- Check: EN/FR user docs (`docs/`) for event-shape mentions
- Modify: `tests/AGENTS.md` only if test files were added/renamed (mirrors 1:1)

**Interfaces:**
- Consumes: everything above.

- [ ] **Step 1: Full pytest** `uv run pytest -q` → PASS (≥85 % coverage gate).
- [ ] **Step 2: Full web** `cd src/profiles/web && npx vitest run && npm run build` → PASS; commit dist if Task 2 didn't already.
- [ ] **Step 3: Lint/types** `uv run ruff format --check . && uv run ruff check . && uv run pylint src/profiles && uv run pyright src/profiles/core` → PASS.
- [ ] **Step 4: Catalogue truth check** — for each row in `log-format.md`: `/usr/bin/grep -rn "\b<EVENT>_OR_HELPER(" src/profiles --include=*.py` (or the helper name) has ≥1 live caller outside telemetry/tests.
- [ ] **Step 5: Commit** `docs(telemetry): log-format catalogue reflects the optimization pass (#268)`.
