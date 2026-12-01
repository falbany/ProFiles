# Logs Optimization — Design

- **Date:** 2026-12-01
- **Status:** Approved (all decisions user-ruled during the 2026-12-01 brainstorm)
- **Issue:** https://github.com/falbany/ProFiles/issues/268 (carries the same content; this
  document is the repo-side record)
- **Predecessors:** #257/#267 (multi-root + watch telemetry), #253/#254 + PR #269
  (`recursive=` → `depth=` rename), #194 (TOAST mirroring)

## Intent and why

`profiles.log` is the documented troubleshooting surface
(`docs/operations/log-format.md`). Today it under-serves that role: scans
emit redundant lines whose timing data is invisible at default verbosity,
config failures don't say which file or line broke, skipped files are
silent, process/trigger attribution is missing, ~15 of ~40 event helpers
can never fire (dead catalogue rows document phantom events), and several
live features log in a foreign format that breaks the one-line grammar.

The goal is **fewer, denser, truthful lines**: every line self-sufficient,
every catalogue row live, every scan attributable.

## Goals

1. One INFO line per scan that answers "what was scanned, how long did it
   take, did anything fail, why did it run" without cross-referencing.
2. Config parse/validation failures report `path`, and where possible
   `line`/`col`/`field`, as first-class grammar keys.
3. Data loss (skipped files) visible at WARNING by default.
4. Process (`pid`) and cause (`trigger`) attribution on the lines that
   need them.
5. Bounded worst-case lines (`COMMAND_OUTPUT`).
6. Catalogue ↔ runtime truth: every documented event has a live caller;
   every live feature logs through the events layer in grammar shape.

## Non-goals

- No log-viewer (web) changes — it parses events generically. **One
  exception:** §2 adds a `trigger` marker to the auto-rescan and barcode
  scan request payloads (small, deliberate web change).
- No structured/JSON log mode, no new log sinks, no external telemetry.
- No millisecond timestamps (user-ruled out: works against the footprint
  goal).
- No rotation configurability knobs (user-ruled out as scope creep).
- No throttling of `SCAN_SKIPPED` (user-ruled: WARNING, unthrottled).
- No `verbose`/level semantics changes beyond the ones specified.

## Anti-goals (what would make this a failure)

- Breaking the documented grep recipes in `log-format.md` (all key-anchored;
  field reordering must keep them working).
- A user-initiated single-root `SCAN_COMPLETE` line changing shape more
  than §1 specifies (conditional-field precedent: `roots=`, `skipped=`,
  `trigger=` appear only when they have something to say).
- Losing any data `SCAN_METRICS` carried (the merge is a pure
  line-count reduction; `rate` is kept).
- Silent failures staying silent (AGENTS.md "No Silent Failures").

## Constraints

- **The grammar is invariant:** `HOSTNAME: EVENT_NAME key="value"
  key=value …`, one line per event, quoted only when the value contains
  spaces or `=` (`_quote` in `events.py`). New fields follow the existing
  casing/format (`duration_ms=%.3f`, `rate=%.2f`).
- **Architecture boundaries** (AGENTS.md): `events.py` stays the source of
  truth; core stays UI-free; the scan pipeline threads new values
  (`skipped`, `trigger`) the same way `depth` is threaded today
  (`ScanTimer` → `scan_complete`).
- **PR #269 dependency:** line shapes in this design use `depth=N` (the
  `recursive=` → `depth=` rename in flight). Either change may land
  first; the second rebases. No other interaction.
- **Quality gates** must stay green: pytest (≥85 % coverage per
  pyproject/CI), ruff format+lint, pylint ≥ 8.0, pyright clean on darwin
  (pyobjc noise is pre-existing/excluded), vitest for the small web
  change.
- **Reordering is safe:** every documented recipe is key-anchored
  (`awk -F'files='` splits on the key name).

## Decided design (user-ruled, 2026-12-01)

### §1 — Merge `SCAN_METRICS` into `SCAN_COMPLETE`, UI-coherent field order

Merged shape (field order mirrors the UI: Directory → Filter → Ext →
Depth, then results, then metrics tail). **The line is unconditional —
every scan emits exactly one `SCAN_COMPLETE`; `duration_ms`/`rate` are
appended only when `scan_metrics` is enabled** (user ruling, since
AMENDED — see below):

```
… INFO … SCAN_COMPLETE dir="base" filter="" ext="*" depth=3 files=284 duration_ms=25.657 rate=11069.10 errors=0
… INFO … SCAN_COMPLETE dir="a" roots=2 filter="" ext="*" depth=3 files=284 duration_ms=25.657 rate=11069.10 errors=0
```

> **AMENDMENT (post-implementation, user-ruled): metrics are always on —
> the `scan_metrics` config key was removed.** One canonical shape beats
> two: `duration_ms` is a plain `float` (no `| None` two-shape design),
> the timer/line gating disappears, and the DEBUG-force side effect
> (`scan_metrics: true` used to force `verbose=DEBUG`) is gone —
> verbosity and metrics are orthogonal. The YAML schema keeps accepting
> the key as a deprecated no-op so existing configs carrying it keep
> loading (`extra="forbid"` would otherwise reject the whole file into
> fallback).

- `SCAN_METRICS` is deleted (catalogue, helper branch, tests, docs).
  `scan_complete()` becomes one unconditional `logger.info`; the
  `ScanTimer` is always created (its cost is two `perf_counter` reads);
  after the amendment the timing tail is unconditional too.
- `rate` **kept** (pure-preservation merge), unconditional after the
  amendment.
- `roots=N` stays immediately after `dir=` when `roots > 1` (#257
  invariant); single-root lines keep the exact shape above.
- `SLOW_SCAN` stays as-is in role and level (WARNING, > 5 s,
  `SLOW_SCAN_THRESHOLD_MS` unchanged) but its tail is re-ordered to
  `dir= [roots=] files= duration_ms= rate= errors=` (rate added in the
  same pass — it is already computed for `SCAN_COMPLETE` and the
  branch only fires when timing ran).
- `errors=` is always emitted (even `errors=0`), matching `SLOW_SCAN`'s
  current behavior.
- The synthetic zero-scan call in `app.py` (no-config case) gains the
  same appended fields.
- Net effect: `scan_metrics:true` users go from 2 lines/scan to 1
  (~25-30 % fewer scan bytes at `verbose=DEBUG`); everyone else goes
  from 0 scan lines to exactly 1 per scan — for the first time every
  scan is visible, attributable and error-counted at default verbosity.

### §2 — Scan attribution: `trigger=`

- `SCAN_COMPLETE` gains optional `trigger=user|watch|barcode|auto`,
  emitted **only when ≠ `user`**, positioned right after `dir=`/`roots=`
  (attribution block) and before `filter=`:

  ```
  … SCAN_COMPLETE dir="base" trigger=watch filter="" ext="*" depth=3 files=284 duration_ms=25.657 rate=11082.31 errors=0
  ```

- Plumbing is **request-payload only** (verified: the watcher's
  `on_change` only bumps `state.watch_seq`; the actual rescan is
  client-driven — the web sees the SSE bump and re-issues `POST
  /api/scan`). `ScanRequest` gains a validated `trigger` field defaulting
  to `user`; it threads through `scan_and_process_dynamic` →
  `_run_scan_pipeline` → `ScanTimer` → `scan_complete()` exactly like
  `depth` does.
- Sources (user-ruled mapping): the web client sends `watch` when
  re-scanning after a `watch_seq` bump, `barcode` for barcode-driven
  scans, and `auto` for every other machine-issued rescan — the periodic
  auto-rescan timer, the 800 ms post-keystroke debounce rescan
  (`scheduleDeferredRescan`), and external-event rescans (odoc
  doc-open, drag-drop config). `user` is reserved for explicit commands
  (Enter, Scan button, directory change, init scan); everything else
  omits the field. Old dists, cURL and CLI callers stay valid via the
  `user` default.
- A separate `WATCH_TRIGGERED` event was **rejected** (would re-add a
  line before every watch rescan, against §1's goal).

### §3 — `CONFIG_INVALID` becomes actionable

Target shapes:

```
… ERROR … CONFIG_INVALID path="/Users/me/.profiles/base.profiles" line=12 col=3 error="ScannerError: mapping values are not allowed here"
… ERROR … CONFIG_INVALID path="/Users/me/.profiles/base.profiles" field="defaults.theme" error="ValidationError: 1 validation error…"
```

- New signature: `config_invalid(logger, *, path, error, line=None,
  col=None, field=None)`. `path` required, first key after the event
  name. `line`/`col` only when the exception carries a ruamel
  `problem_mark` (syntax errors; display 1-based). `field` from
  pydantic's `loc` when available (schema errors), rendered as a
  dotted path.
- Stretch (not a blocker): best-effort key→line lookup via the ruamel
  `CommentedMap` `lc` data for schema errors.
- The YAML syntax-error branch (`core/config/reader.py:144-156`) emits
  this event instead of the current multi-line plain `logger.error`
  (grammar restored; fallback-to-defaults behavior unchanged).
- `app.py:237` and `app.py:253` pass `path=` as a key.
- `CONFIG_RELOAD_FAILED` and `CONFIG_CREATE_FAILED` gain a required
  `path=` key the same way.

### §4 — `SCAN_SKIPPED` → WARNING + `skipped=N`

- Per-entry `SCAN_SKIPPED` moves DEBUG → **WARNING** (user-ruled). No
  throttle — a flood *is* the signal (implementer note: this was flagged
  as my call and accepted; do not add caps).
- `SCAN_COMPLETE` gains `skipped=N`, emitted **only when N > 0**, at the
  end of the line (after `errors=`). Healthy lines stay byte-stable.
- The pipeline counts per-entry skips (the same events it already emits)
  and threads the total to `scan_complete(skipped=N)`.
- `SCAN_ROOT_SKIPPED` stays DEBUG — expected group filtering (#257), not
  data loss.

### §5 — `pid=` on `APP_STARTED`

`pid` is the first field, always present; `version`/`headless`/
`python`/`os` unchanged after it. Disambiguates interleaved instances
after a desktop handoff.

**Emission hoists to the common `run()` path** (builder-check finding:
today only headless-with-file emits `APP_STARTED`, gated at
`app.py:469` — desktop GUI, `--server-only` and headless-without-file
never do). The event fires exactly once per process from the common
branch point after logging is reconfigured, so every mode gets the
instance marker; the gated headless emission is removed. This emission
is also the uptime anchor for `APP_CLOSED`.

### §6 — Bounded `COMMAND_OUTPUT`

- Module constant `COMMAND_OUTPUT_MAX_CHARS = 2000` in `events.py`.
- When `output` exceeds the cap: keep the **first** 2000 chars and append
  `truncated=true` after `output=`. The escape rule
  (`\r\n`/`\n` → `\\n`) applies before truncation, so the line stays a
  single grammar-valid line.

### §7 — Catalogue ↔ reality audit

Rule: **every catalogue row has ≥ 1 runtime caller; every live feature
logs through its designed helper.**

- **Wire — feature/endpoint silent (corrected during fact-check: these
  features emit nothing at all — the 6 raw `logger.*` calls in
  `core/actions.py` belong to launch-workflow debug and CSV/image
  export, not to these features):**
  - `hash_computed` ← the `/api/actions/hash` route (success `status="ok"`
    with `duration_ms`; failures `status="failed"` before the HTTP error).
  - `file_revealed` ← `core/actions.reveal_in_file_manager` (ok/failed).
  - `external_opened` ← `core/actions.open_folder` and
    `core/actions.open_terminal_in_directory` (`kind="folder"` /
    `"terminal"`, ok/failed).
  - `hash_verified` **moves to the delete bucket**: the verify flow
    compares against the clipboard *in the browser*; the server never
    sees the outcome, and the `POST /api/logs/client` relay is
    toast-specific (`events.toast(...)`), not a generic grammar channel.
  - `config_reloaded` / `config_reload_failed` ← `POST
    /api/config/reload` success / `ValueError`-400 / missing-path
    degrade (`server/routes/config.py:389-425`).
  - `APP_CLOSED uptime_s=N` ← every shutdown path (desktop lifecycle
    stop, server-only exit, headless exit). `uptime_s` measured from
    `APP_STARTED`.
  - `config_reloaded` / `config_reload_failed` ← `POST
    /api/config/reload` success/failure (`server/routes/config.py:389`).
  - `APP_CLOSED uptime_s=N` ← every shutdown path (desktop lifecycle
    stop, server-only exit, headless exit). `uptime_s` measured from
    `APP_STARTED`.
- **Delete — Tk-era, no web feature** (helper + its tests + `log-format.md`
  catalogue row + `telemetry/__init__` export): `theme_switched`,
  `lang_switched`, `wcag_contrast_faint` (and `THEME_SWITCHED`'s
  `warnings=N` param goes with it), `filter_changed`, `filter_rejected`.
- **Verify-then-delete:** `app_restarting`, `app_launched`,
  `app_gui_failed` (confirm whether any restart flow should emit them);
  the `log_rotated()` helper (the event stays — the rotating handler
  emits via `LOG_ROTATED_MSG`).
- If verification finds a live caller this audit missed, that wins over
  this list — verify before deleting.

### §8 — Grammar & footprint sweep

- Route the raw `logger.*` calls through `events.py` helpers (new
  helpers where none fits — existing naming style) or, at minimum,
  enforce single-line `EVENT_NAME key=value` grammar. Known inventory
  (counts from grep, re-verify at implementation):
  `desktop/appkit_events.py` (10 — odoc document events),
  `core/environment/workflow.py` (6), `core/actions.py` (6 —
  launch-workflow debug + CSV/image export results), `core/config/reader.py`
  (4 — two covered by §3), `desktop/launcher.py` (3),
  `server/routes/actions.py` (1 — barcode format warning),
  `core/processing/column_extractor.py` (1).
- `WEB_CLIENT ua=` truncated to 80 chars.
- Add one AGENTS.md pre-commit checklist line: "no raw multi-line logging
  outside the events layer".

### §9 — `SERVER_STARTED`: log the initial bind

```
… INFO … SERVER_STARTED host="127.0.0.1" port=8088
```

- INFO, emitted once the server reaches the serving state (the point
  where `desktop/lifecycle.py` currently considers startup successful)
  **and** on the server-only/CLI path. Complements `BIND_CHANGED`
  (rebinds only today).

## Explicitly rejected (decided during brainstorming)

- Delete `SLOW_SCAN` too — loses the only WARNING-level scan signal;
  `grep SLOW_SCAN` stays the one-command post-mortem.
- Aggregate-only `SCAN_SKIPPED` — per-entry WARNING names the blocked
  path; `skipped=N` carries the volume.
- Trim `SCAN_METRICS` fields but keep the event — still 2 lines/scan at
  DEBUG, still invisible at INFO, and an un-attributed metrics line
  violates the self-contained-line principle.
- Rename to `SCAN_DONE` — pure churn.
- Optional `path=` on `CONFIG_INVALID` — every call site has a path in
  hand; optional means someone omits it again.
- Keep dead helpers "for future use" — dead code + lying docs; git
  preserves them.
- Separate `WATCH_TRIGGERED` event — re-adds a line per watch rescan.
- Millisecond timestamps, rotation knobs — out per user ruling.

## What's left to the builder

- Exact per-call dispositions inside the §8 sweep (which raw call becomes
  which event; new helper names where none fits — follow the existing
  naming style).
- Pydantic `loc` → dotted `field=` rendering; ruamel mark → 1-based
  `line`/`col` extraction (including the safe-attribute fallback when a
  mark is absent).
- Shutdown hook placement for `APP_CLOSED`: **decided** — per-mode exit
  paths in `app.py` (headless `finally`, server-only exit, GUI exit),
  NOT `BackgroundServer.stop()` (which also runs on LAN rebinds and
  failed starts); uptime anchored at the common-path `APP_STARTED`
  (§5). `SERVER_STARTED`: decided — first successful `start()` only,
  guarded by an instance flag so `rebind()` (stop+start) stays silent.
- `trigger` request-payload field name/markers in the web client
  (`auto`, `barcode`) and its absence-tolerant server default.
- Test file/fixture organization per `tests/AGENTS.md` (which mirrors
  `src/` 1:1).
- Doc edits in `docs/operations/log-format.md` (catalogue rows, example
  block, "Slowest scans" recipe → `grep 'SCAN_COMPLETE' | awk
  -F'duration_ms='`) and EN/FR user docs if they mention event shapes.

## Verification sketch (builder refines into the plan)

- pytest: merged-line shapes (single-root byte-stability, `roots=`/
  `skipped=`/`trigger=` conditionality), `CONFIG_INVALID` key/optional
  fields per failure mode, `SCAN_SKIPPED` level, `COMMAND_OUTPUT`
  truncation boundary, §7 rewires (actions routes now emit the four
  helpers), reload endpoint events, `APP_CLOSED`/`SERVER_STARTED`, §7
  deletions removing their tests.
- vitest: auto-rescan/barcode payloads carry `trigger`.
- Docs: catalogue has no row without a caller; recipes updated and
  actually executable against a sample log block in the doc.
