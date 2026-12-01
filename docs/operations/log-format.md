# Log Format

ProFiles writes structured telemetry to `profiles.log` using a key=value grammar.

## Grammar

Every line follows this shape:

```
<timestamp> - <LEVEL>  - <hostname>: <EVENT_NAME> key="value" key=value ...
```

| Token | Format | Example |
|---|---|---|
| `timestamp` | `YYYY-MM-DD HH:MM:SS` | `2026-08-29 13:01:15` |
| `LEVEL` | `DEBUG` / `INFO` / `WARNING` / `ERROR` (4-char pad) | `INFO ` |
| `hostname` | short machine name | `MACBOOKFA.LOCAL` |
| `EVENT_NAME` | UPPER_SNAKE_CASE | `SCAN_COMPLETE` |
| `key` | lowercase_snake_case | `dir` |
| `value` | quoted if it contains spaces or `=`; bare otherwise | `"base"` / `284` |

## Event Catalogue

| Event | When emitted | Fields |
|---|---|---|
| `APP_STARTED` | App startup — exactly once per process, from the common `run()` path (every mode: GUI, server-only, headless); anchors `APP_CLOSED` uptime | `pid`, `version`, `headless`, `python` (optional), `os` (optional) |
| `APP_CLOSED` | App shutdown — exactly once per process, on every mode's exit path (headless, server-only, GUI); silent when `APP_STARTED` never fired (e.g. a configuration failure exited first) | `uptime_s` |
| `APP_RESTARTING` | About to spawn new instance | — |
| `APP_LAUNCHED` | New process spawned | `command` |
| `APP_GUI_FAILED` | Tk root creation or restart failed | `error` |
| `CONFIG_LOADED` | Config file parsed successfully | `path`, `mode`, `release` |
| `CONFIG_RELOADED` | Config reloaded after file change | `path` |
| `CONFIG_CREATED` | Starter config written | `path` |
| `CONFIG_INVALID` | YAML syntax or schema error in a config file — `path` always first; `line`/`col` (1-based) only for syntax errors carrying a ruamel `problem_mark`; `field` (dotted key path) only for single-error schema violations; `error` last, line breaks escaped | `path`, `line`, `col`, `field`, `error` |
| `CONFIG_RELOAD_FAILED` | Reload raised | `path`, `error` |
| `CONFIG_CREATE_FAILED` | Starter write failed | `path`, `error` |
| `SCAN_COMPLETE` | Directory scan finished — exactly one line per scan (INFO, unconditional); `duration_ms`/`rate` appended only when `scan_metrics` is enabled | `dir`, `roots` (multi-root scans only), `filter`, `ext`, `depth` (`1` = selected directory only, N = N levels below it), `files`, `duration_ms` + `rate` (scan_metrics only), `errors` (always, even `0`), `skipped` (only when > 0, always last) |
| `SLOW_SCAN` | Timed scan slower than 5 s (WARNING) | `dir`, `roots` (multi-root scans only), `files`, `duration_ms`, `errors` |
| `SCAN_FAILED` | Scan exception | `dir`, `error` |
| `SCAN_SKIPPED` | A file or entry was skipped during the walk (unreadable, unresolvable) — data loss visible by default (WARNING, deliberately unthrottled); the per-scan total rides on `SCAN_COMPLETE`'s `skipped=` | `path`, `error` |
| `SCAN_ROOT_SKIPPED` | A configured root missing on disk was excluded from the scan/watch set (DEBUG) | `root`, `reason` |
| `WATCH_ENABLED` | Watcher set (re)built — user enable or scan re-target | `roots` |
| `WATCH_DISABLED` | Watcher set stopped — INFO on user disable, WARNING with `reason` on degradation | `roots`, `reason` |
| `WATCH_ERROR` | One root's watcher died; the others keep watching (WARNING) | `root`, `error`, `remaining` |
| `THEME_SWITCHED` | User changed theme | `value`, `warnings` |
| `LANG_SWITCHED` | User changed language | `value` |
| `WCAG_CONTRAST_FAINT` | Theme pair below AA ratio | `pair`, `ratio`, `fg`, `bg` |
| `FILE_OPEN_CONFIG` | User opened config file | `path` |
| `FILE_OPEN_LOG` | User opened log file | `path` |
| `FILE_NOT_FOUND` | Launch target missing | `path` |
| `FILE_NOT_A_FILE` | Path is not a file | `path` |
| `FILE_LAUNCHED` | User launched a file (audit) | `path`, `version`, `user`, `args` |
| `FILE_LAUNCH_FAILED` | Launch raised | `path`, `error` |
| `FILE_DELETED` | File removed | `path` |
| `FILE_DELETE_FAILED` | Delete raised | `path`, `error` |
| `WORKFLOW_STEP` | Workflow step ran | `index`, `total`, `action`, `result` |
| `WORKFLOW_STEP_FAILED` | Step raised (failmode=warn/skip) | `failmode`, `action` |
| `WORKFLOW_ABORTED` | Step raised (failmode=abort) | `reason` |
| `PROCESSING_FAILED` | Per-file error | `path`, `error` |
| `COMMAND_TIMEOUT` | Exec timeout | `timeout_s`, `command` |
| `COMMAND_EXIT` | Exec finished (DEBUG) | `code`, `command` |
| `COMMAND_FAILED` | Exec exception | `error`, `command` |
| `COMMAND_OUTPUT` | Blocking command finished — captured stdout+stderr, INFO on success / WARNING otherwise | `code`, `command`, `output` (line breaks escaped as `\n`; capped at 2000 chars of escaped text, `truncated=true` appended when cut) |
| `FILE_REVEALED` | Right-click → Reveal | `path`, `status`, `error` |
| `EXTERNAL_OPENED` | Right-click → Open folder / Open terminal | `kind`, `path`, `status`, `reason`, `error` |
| `FILTER_CHANGED` | Right-click → Filter applied | `kind`, `value` |
| `FILTER_REJECTED` | Right-click → Filter pre-check failed | `kind`, `reason`, `value` |
| `HASH_COMPUTED` | Right-click → Hash computed | `algorithm`, `path`, `status`, `duration_ms`, `error`, `reason` |
| `HASH_VERIFIED` | Right-click → Hash verified against clipboard | `algorithm`, `path`, `match`, `status`, `reason`, `error` |
| `WEB_CLIENT` | Web UI client connected / reconnected after an idle gap / disconnected after going silent (dedup per client IP; idle threshold 120 s) | `event` (`connected` / `reconnected` / `disconnected`), `ip`, `path`, `ua`, `idle_s` |
| `BIND_CHANGED` | Server rebound between LAN exposure and loopback (status-bar LAN toggle) | `host`, `lan` |
| `BIND_CHANGE_FAILED` | Rebind request failed; the server reverted to the previous address | `host`, `error` |
| `SERVER_STARTED` | Background server first reached the serving state — the initial bind of the process (INFO; rebinds stay silent, they emit `BIND_CHANGED`) | `host`, `port` |

## Examples

```
2026-08-29 13:01:15 - INFO  - MACBOOKFA.LOCAL: APP_STARTED pid=4321 version="0.11.0-rc.2" headless=false
2026-08-29 13:01:15 - INFO  - MACBOOKFA.LOCAL: SERVER_STARTED host="127.0.0.1" port=8088
2026-08-29 13:01:15 - INFO  - MACBOOKFA.LOCAL: SCAN_COMPLETE dir="base" filter="" ext=* depth=10 files=284 duration_ms=25.657 rate=11069.10 errors=0
2026-08-29 13:01:22 - INFO  - MACBOOKFA.LOCAL: THEME_SWITCHED value=dark warnings=2
2026-08-29 13:01:22 - WARNING - MACBOOKFA.LOCAL: WCAG_CONTRAST_FAINT pair="border/surface" ratio=4.22 fg=#7A7680 bg=#121212
2026-08-29 13:01:30 - INFO  - MACBOOKFA.LOCAL: FILE_LAUNCHED path="/Users/falbany/.../README.md" version="0.11.0-rc.2" user="falbany" args="-"
2026-08-29 13:01:40 - INFO  - MACBOOKFA.LOCAL: COMMAND_OUTPUT code=0 command="run_tests.cmd" output="42 passed\n0 failed"
2026-08-29 13:01:45 - ERROR - MACBOOKFA.LOCAL: CONFIG_INVALID path=/Users/falbany/.profiles line=12 col=3 error="ScannerError: mapping values are not allowed here"
2026-08-29 13:01:51 - INFO  - MACBOOKFA.LOCAL: APP_CLOSED uptime_s=36
```

> With `scan_metrics: false` the `SCAN_COMPLETE` line is still emitted,
> without the `duration_ms=`/`rate=` tail:
> `SCAN_COMPLETE dir="base" filter="" ext=* depth=10 files=284 errors=0`.

> The app emits SemVer versions (e.g. `0.11.0-rc.2`) since v0.9.0; older logs may
> show CalVer strings such as `2026.8.0`.

## Useful Grep Examples

**All failed scans:**
```bash
grep 'SCAN_FAILED' profiles.log
```

**Themes that produced contrast warnings:**
```bash
grep 'THEME_SWITCHED.*warnings=[1-9]' profiles.log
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

**All right-click filter changes:**
```bash
grep 'FILTER_CHANGED' profiles.log
```

**All hash verifications that mismatched (WARNING):**
```bash
grep 'HASH_VERIFIED.*match=false' profiles.log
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
