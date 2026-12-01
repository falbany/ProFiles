# Log Format

ProFiles writes structured telemetry to `profiles.log` using a key=value grammar.

## Grammar

Every line follows this shape:

```
<timestamp> - <LEVEL> - <hostname>: <EVENT_NAME> key="value" key=value ...
```

| Token | Format | Example |
|---|---|---|
| `timestamp` | `YYYY-MM-DD HH:MM:SS` | `2026-08-29 13:01:15` |
| `LEVEL` | `DEBUG` / `INFO` / `WARNING` / `ERROR` / `CRITICAL` (4-char min width) | `INFO` |
| `hostname` | short machine name | `MACBOOKFA.LOCAL` |
| `EVENT_NAME` | UPPER_SNAKE_CASE | `SCAN_COMPLETE` |
| `key` | lowercase_snake_case | `dir` |
| `value` | quoted if empty or contains spaces, `"`, or `=` (some string fields are always quoted); bare otherwise | `"my dir"` / `284` |

## Event Catalogue

| Event | When emitted | Fields |
|---|---|---|
| `APP_STARTED` | App startup — exactly once per process, from the common `run()` path (every mode: GUI, server-only, headless); anchors `APP_CLOSED` uptime (INFO) | `pid`, `version`, `headless`, `python` (optional), `os` (optional) |
| `APP_CLOSED` | App shutdown — exactly once per process, on every mode's exit path (headless, server-only, GUI); silent when `APP_STARTED` never fired (e.g. a configuration failure exited first) (INFO) | `uptime_s` |
| `UNCAUGHT_EXCEPTION` | Unhandled exception reached `sys.excepthook` (CRITICAL) | `type`, `error` |
| `LOG_ROTATED` | Log file rotated on size limit — emitted as the first line of the fresh log file (INFO) | `old_size_bytes` |
| `CONFIG_LOADED` | Config file parsed successfully (INFO) | `path`, `mode`, `release` |
| `CONFIG_RELOADED` | Config reloaded via `/api/config/reload` (INFO) | `path` |
| `CONFIG_CREATED` | Starter config written (INFO) | `path` |
| `CONFIG_INVALID` | Config file unusable — YAML syntax error, schema violation, or launch-time missing/unreadable config (ERROR); `path` always first; `line`/`col` (1-based) only for syntax errors carrying a ruamel `problem_mark`; `field` (dotted key path) only for single-error schema violations; launch-time config-not-found and load failures omit `line`/`col`/`field`; `error` last, line breaks escaped | `path`, `line` (optional), `col` (optional), `field` (optional), `error` |
| `CONFIG_RELOAD_FAILED` | Config reload failed — file missing or load raised (ERROR) | `path`, `error` |
| `CONFIG_CREATE_FAILED` | Starter write failed (ERROR) | `path`, `error` |
| `SCAN_COMPLETE` | Directory scan finished — exactly one line per scan (INFO, unconditional); `duration_ms`/`rate` appended only when `scan_metrics` is enabled | `dir`, `roots` (multi-root scans only), `trigger` (`watch` / `barcode` / `auto`; omitted for `user` scans), `filter`, `ext`, `depth` (`1` = selected directory only, N = N levels below it), `files`, `duration_ms` + `rate` (`scan_metrics` only), `errors` (always, even `0`), `skipped` (only when > 0, always last) |
| `SLOW_SCAN` | Timed scan slower than 5 s (WARNING) | `dir`, `roots` (multi-root scans only), `files`, `duration_ms`, `rate`, `errors` |
| `SCAN_FAILED` | Scan exception (WARNING) | `dir`, `error` |
| `SCAN_SKIPPED` | A file or entry was skipped during the walk (unreadable, unresolvable) — data loss visible by default (WARNING, deliberately unthrottled); the per-scan total rides on `SCAN_COMPLETE`'s `skipped=` | `path`, `error` |
| `SCAN_ROOT_SKIPPED` | A configured root missing on disk was excluded from the scan/watch set (DEBUG) | `root`, `reason` |
| `WATCH_ENABLED` | Watcher set (re)built — user enable or scan re-target (INFO) | `roots` |
| `WATCH_DISABLED` | Watcher set stopped — INFO on user disable, WARNING with `reason` on degradation | `roots`, `reason` (degradation only) |
| `WATCH_ERROR` | One root's watcher died; the others keep watching (WARNING) | `root`, `error`, `remaining` |
| `FILE_OPEN_CONFIG` | User opened config file (INFO) | `path` |
| `FILE_OPEN_LOG` | User opened log file (INFO) | `path` |
| `FILE_NOT_FOUND` | Launch or delete target missing (WARNING) | `path` |
| `FILE_NOT_A_FILE` | Delete target is not a file (WARNING) | `path` |
| `FILE_LAUNCHED` | User launched a file — audit (INFO) | `path`, `version` (optional), `user` (optional), `args` (optional) |
| `FILE_LAUNCH_FAILED` | Launch failed or raised (ERROR) | `path`, `error` |
| `FILE_DELETED` | File removed (INFO) | `path` |
| `FILE_DELETE_FAILED` | Delete raised (ERROR) | `path`, `error` |
| `FILE_EXPORTED` | Server-side export written for the web UI (CSV / image) — INFO on success, ERROR on failure | `kind`, `path`, `status` (`ok` / `failed`), `error` (failures only) |
| `WORKFLOW_STEP` | Workflow step ran (INFO) | `index`, `total`, `action`, `result`, `phase` |
| `WORKFLOW_STEP_FAILED` | Step raised (`failmode=warn` / `skip`) (WARNING) | `failmode`, `action` |
| `WORKFLOW_ABORTED` | Step raised (`failmode=abort` or `on_failure=stop`) (ERROR) | `reason` |
| `PROCESSING_FAILED` | Per-file error during scan processing (ERROR) | `path`, `error` |
| `COMMAND_TIMEOUT` | Exec timeout (WARNING) | `timeout_s`, `command` |
| `COMMAND_EXIT` | Exec finished (DEBUG) | `code`, `command` |
| `COMMAND_FAILED` | Exec exception (ERROR) | `error`, `command` |
| `COMMAND_OUTPUT` | Blocking command finished — captured stdout+stderr, INFO on success / WARNING otherwise | `code`, `command`, `output` (line breaks escaped as `\n`; capped at 2000 chars of escaped text), `truncated` (`true`, appended only when cut) |
| `TRACE` | Internal debug note from a subsystem (DEBUG) — plain prose, no key-value splitting | `component`, `msg` (line breaks escaped as `\n`) |
| `DEGRADED` | A degradation the app survives (WARNING) — single-line reason; real tracebacks stay owned by the crash hook | `component`, `operation`, `error` (line breaks escaped as `\n`) |
| `ODOC_CAPTURE` | macOS open-document capture flow (#188) — armed with the pump window, done with the captured count (INFO); `pid` lives on `APP_STARTED` | `stage` (`armed` / `done`), `timeout_s` (`armed`, only when > 0), `count` (`done`, only when > 0) |
| `FILE_REVEALED` | Right-click → Reveal (DEBUG) | `path`, `status` (`ok` / `failed`), `error` (failures only) |
| `EXTERNAL_OPENED` | Right-click → Open folder / Open terminal (DEBUG) | `kind` (`folder` / `terminal`), `path`, `status`, `reason` (optional), `error` (optional) |
| `HASH_COMPUTED` | Right-click → Hash computed — INFO on `ok`, DEBUG on `failed` / `rejected` | `algorithm`, `path`, `status` (`ok` / `failed` / `rejected`), `duration_ms` (`ok` only), `error` (`failed` only), `reason` (`rejected` only) |
| `TOAST` | UI toast notification mirrored into the log (DEBUG) | `source` (`server` / `web`), `kind`, `applied` (optional, server handoff events only), `msg` |
| `WEB_CLIENT` | Web UI client connected / reconnected after an idle gap / disconnected after going silent (INFO; dedup per client IP; idle threshold 120 s) | `event` (`connected` / `reconnected` / `disconnected`), `ip`, `path` (`connected` / `reconnected`), `ua` (`connected` only, capped at 80 chars), `idle_s` (`disconnected` only) |
| `BIND_CHANGED` | Server rebound between LAN exposure and loopback — status-bar LAN toggle (INFO) | `host`, `lan` |
| `BIND_CHANGE_FAILED` | Rebind request failed; the server reverted to the previous address (WARNING) | `host`, `error` |
| `SERVER_STARTED` | Background server first reached the serving state — the initial bind of the process (INFO; rebinds stay silent, they emit `BIND_CHANGED`) | `host`, `port` |

## Examples

```
2026-08-29 13:01:15 - INFO - MACBOOKFA.LOCAL: CONFIG_LOADED path=/Users/falbany/.profiles mode="launch resolution" release="2026.1"
2026-08-29 13:01:15 - INFO - MACBOOKFA.LOCAL: APP_STARTED pid=4321 version="0.11.0-rc.2" headless=false
2026-08-29 13:01:15 - INFO - MACBOOKFA.LOCAL: SERVER_STARTED host="127.0.0.1" port=8088
2026-08-29 13:01:15 - INFO - MACBOOKFA.LOCAL: WEB_CLIENT event="connected" ip="127.0.0.1" path=/ ua="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)"
2026-08-29 13:01:15 - INFO - MACBOOKFA.LOCAL: SCAN_COMPLETE dir=base filter="" ext=* depth=10 files=284 duration_ms=25.657 rate=11069.10 errors=0
2026-08-29 13:01:22 - INFO - MACBOOKFA.LOCAL: SCAN_COMPLETE dir=base trigger=watch filter="" ext=* depth=10 files=285 duration_ms=19.420 rate=14675.59 errors=0
2026-08-29 13:01:30 - INFO - MACBOOKFA.LOCAL: FILE_LAUNCHED path=/Users/falbany/docs/README.md version="0.11.0-rc.2" user="falbany" args="-"
2026-08-29 13:01:40 - INFO - MACBOOKFA.LOCAL: COMMAND_OUTPUT code=0 command="run_tests.cmd" output="42 passed\n0 failed"
2026-08-29 13:01:45 - ERROR - MACBOOKFA.LOCAL: CONFIG_INVALID path=/Users/falbany/.profiles line=12 col=3 error="ScannerError: mapping values are not allowed here"
2026-08-29 13:01:51 - INFO - MACBOOKFA.LOCAL: APP_CLOSED uptime_s=36
```

> With `scan_metrics: false` the `SCAN_COMPLETE` line is still emitted,
> without the `duration_ms=`/`rate=` tail:
> `SCAN_COMPLETE dir=base filter="" ext=* depth=10 files=284 errors=0`.

> The app emits SemVer versions (e.g. `0.11.0-rc.2`) since v0.9.0; older logs may
> show CalVer strings such as `2026.8.0`.

## Useful Grep Examples

**All failed scans:**
```bash
grep 'SCAN_FAILED' profiles.log
```

**Largest scans by file count:**
```bash
grep 'SCAN_COMPLETE' profiles.log | awk -F'files=' '{print $2 " " $0}' | sort -nr | head
```

**Slowest scans (metrics-enabled sessions only):**
```bash
grep 'SCAN_COMPLETE' profiles.log | awk -F'duration_ms=' '{print $2}' | sort -nr | head
```

**Audit trail (who launched what):**
```bash
grep 'FILE_LAUNCHED' profiles.log
```

**Client connections (who opened the web UI):**
```bash
grep 'WEB_CLIENT' profiles.log
```

**Watch degradation post-mortem (which root dropped, what survived):**
```bash
grep -E '(WATCH_ERROR|WATCH_DISABLED.*reason=|SCAN_ROOT_SKIPPED)' profiles.log
```

**All right-click reveal/launch failures:**
```bash
grep -E '(FILE_REVEALED.*status="failed"|FILE_LAUNCH_FAILED)' profiles.log
```

## See Also

- `src/profiles/core/telemetry/events.py` — event helper source of truth
- `tests/core/telemetry/test_events.py` — one test per event
