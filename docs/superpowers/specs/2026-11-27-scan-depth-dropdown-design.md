# Scan Depth Dropdown (Issue #240) — Design

- **Date**: 2026-11-27
- **Status**: Reviewed — builder check passed 2026-11-27 (4 findings, all resolved from existing rulings; see "Builder check" at the end); awaiting user approval
- **Issue**: [#240 — feat(ui): scan depth dropdown in SearchBar — replaces the Recursive checkbox](https://github.com/falbany/ProFiles/issues/240)
- **Rulings**: agreed with the user 2026-11-26 (issue Decisions) and 2026-11-27 (brainstorm playback, "agree all"; dropdown granularity = every level 1–25)

## Intent

One-click scan-depth control in the web UI. Today the depth is only settable
via `max_search_depth` in the `.profiles` file; the UI exposes only a
Recursive on/off checkbox. A **Depth dropdown** replaces that checkbox in the
SearchBar so users can dial the scan depth per scan without editing the file —
useful on slow/deep shares (SMB/NFS) and for quick one-level lookups.

## Ruled decisions (not open for the builder)

1. **The dropdown lists every level from 1 to max(configured depth, 25),
   plus an "∞ (unlimited)" entry after that** (amended twice by the user
   2026-11-27: fixed 25 cap → ∞ added → dynamic cap). No sparse preset
   list. The floor of the cap is the global constant `MIN_UI_SCAN_CAP = 25`
   (renamed from `MAX_UI_SCAN_DEPTH`) in
   `src/profiles/web/src/utils/scanDefaults.ts`; **the configured value is
   never clamped away** — a config-40 directory offers exactly 40. Accepted
   edge: a huge configured depth makes a long dropdown (the file is the
   power path, and ∞ sits next to it). No magic number in the component.
2. **Session-only.** The picked depth is UI state only; it is **never**
   written back to the `.profiles` file. The file's `max_search_depth`
   remains the source of the initial value.
3. **`recursive_search` is deprecated**, superseded by the broader
   `max_search_depth`: parsed but ignored, deprecation warning surfaced,
   docs marked, removed from the web config types, hard removal in a future
   release.
4. **Initial value** follows the same fallback chain the scanner already
   applies (`_resolve_scan_config`, `src/profiles/core/processing/scanner.py:121`):
   matching machine config's `max_search_depth` → global `max_search_depth`
   → `DEFAULT_MAX_SEARCH_DEPTH` (10, `src/profiles/utils/file_utils.py:27`) —
   **floored at 1** (config `0` stays root-only), **never clamped above**:
   the dynamic cap (decision 1) is built from this same value, so it is
   always selectable. It re-resolves on page load and whenever the
   active directory changes (dropdown snaps to the new directory's resolved
   value).
5. **Explicit user intent wins.** For a scan triggered from the UI, the
   picked depth overrides the config-derived effective depth — the same
   precedence the checkbox has today (`recursive_override=payload.recursive`
   in `src/profiles/server/routes/scan.py`). The configured value is never
   clamped away (dynamic cap): a user whose file config says 40 sees 40 in
   the dropdown and scans to 40; they can still pick lower or ∞ for that
   scan. The CLI/headless path keeps honoring the file value as-is.
6. **Semantics** (wording corrected after the builder check — the original
   implied N−1 levels below the root, conflicting with the issue of record):
   depth 1 = selected directory only (exactly today's unchecked checkbox);
   depth N > 1 = recursive scan with scanner `max_depth = N`, i.e. **N
   directory levels below the selected directory** — equivalent to today's
   checked checkbox bounded by `max_search_depth` (verified: `_scan_subtree`
   starts at `current_depth=1` for first-level subdirectories,
   `src/profiles/utils/file_utils.py:187,219`). Config number and UI number
   are the same unit — no conversion anywhere. Accepted corollary: "root +
   direct children only" (exactly one level below the root) is not directly
   selectable — inherent to the ruled depth-1 = recursive-off mapping. Pin
   with a fixture test (3-level tree).
7. **"∞ (unlimited)" after 25** (ruled 2026-11-27, amending decision 1):
   scanning with no depth limit. Implemented as a **finite sentinel depth**
   (`UNLIMITED_SCAN_DEPTH = 2^31-1`, `utils/scanDefaults.ts`) — UI state, the
   request, and the core all stay plain integers, and the sentinel rides the
   exact code path a config `max_search_depth: 999999` already exercises, so
   no core or API type changes. The **initial value can never be ∞** (the
   config cannot express it): ∞ is always an explicit session pick, and a
   directory change / config reload snaps back to the config-resolved value
   like any other pick. Symlink-cycle safe — the walker never descends into
   directory symlinks (`file_utils.py:164`, `follow_symlinks=False`).

## Goals

- Replace the Recursive checkbox with the Depth select, same position in the
  SearchBar, always visible, triggering the same debounced rescan path.
- Depth changes flow through the existing scan request → server → scanner
  pipeline with explicit-intent precedence.
- Deprecate `recursive_search` cleanly (file parsers stay tolerant, warnings
  guide users to `max_search_depth`).

## Non-goals

- No write-back of UI state to the `.profiles` file.
- No change to CLI/headless depth handling (`max_search_depth` file behavior
  unchanged there).
- No change to `recursive_search`'s parse tolerance yet (hard removal is a
  future release).
- No sparse option list, no free-form numeric input.

## Anti-goals (would make this a failure)

- Breaking existing `.profiles` files that set `recursive_search`
  (must load with a warning, never fail).
- A stale cached front-end breaking against the new server
  (legacy `recursive` request field must keep working).
- Hiding the control or moving it around (user's stable-position preference).

## Mechanics by layer

### Core (small, mirror of `recursive_override`)

- Thread a `max_depth_override: int | None = None` parameter through
  `_resolve_scan_config` → `scan_and_process` → `scan_and_process_dynamic`,
  exactly mirroring `recursive_override`. Precedence inside
  `_resolve_scan_config`:
  `max_depth_override` → `active.max_search_depth` → `config.max_search_depth`
  → `DEFAULT_MAX_SEARCH_DEPTH`.
- `effective_search_boundary` (scanner.py:163, used by watch-mode #223)
  stays the reuse point for the server payload (below) and gains one
  optional `max_depth_override` pass-through so the watch probe can match
  the picked depth (decision 7).
- No new modules; the core `__init__` surface grows only if the server needs
  the boundary helper re-exported (it may import the subpackage directly —
  builder's call per AGENTS.md import rules).

### Server

- **GET `/api/config` payload** (`src/profiles/server/routes/config.py:125-142`):
  remove `recursive_search` (line 129); add `max_search_depth` = the resolved
  effective depth for `state.active_directory`, computed via
  `effective_search_boundary(str(state.active_directory), cfg, recursive=True)`
  (reuse — do not re-implement the chain). The route already resolves the
  active config, so this is one call.
- **POST `/api/scan` `ScanRequest`** (`src/profiles/server/routes/scan.py:38-42`,
  `recursive: bool = True` today): add `max_depth: int | None = None`
  (validated ≥ 1; **no upper bound at the API** — the 25 cap is a UI
  concern, documented as such); change `recursive` to `bool | None = None`
  as a legacy field (stale cached front-end tolerance). One derived
  `eff_recursive`, computed before any use:
  - `max_depth` present → `eff_recursive = (max_depth > 1)` and the depth
    override is passed (explicit intent wins);
  - else `recursive` present → `eff_recursive = payload.recursive` (today's
    behavior verbatim; depth from the config chain);
  - **neither present** → `eff_recursive = True` (today's absence meaning —
    reachable via a stale SW-cached client whose `recursive_search` sync went
    `undefined`; my call, keeps the anti-goal path working).
  The derived `eff_recursive` replaces `payload.recursive` **throughout the
  route**, including the watch-mode block (`state.watch_recursive`,
  `same_watch_target`, `_start_watcher(recursive=…)`, scan.py:77-90) and
  `recursive_override=` — a `max_depth`-only request must not leave the
  watcher `None` (restart churn / root-only probe). `effective_search_boundary`
  gains the optional `max_depth_override` pass-through (see Core) so the
  watch probe samples the same depth the scan walks — today it samples the
  config depth while the scan honors the picked one, which already misses
  triggers whenever the pick exceeds the config value; for ∞ the watcher
  natively supports an unbounded probe (`max_depth=None`, watcher.py:38,70).
  The route passes the picked depth (sentinel for ∞) into `_start_watcher`.

### Web front-end

- `utils/scanDefaults.ts` (today holds only `mergeDirectoryPreference` —
  additive change): add `MIN_UI_SCAN_CAP = 25` (floor of the dynamic cap),
  `buildDepthOptions(configDepth: number): number[]`
  (1..max(configDepth, MIN_UI_SCAN_CAP)), `clampDepth(n)` (floors at 1
  only — config values are never clamped above; the floor preserves config
  `max_search_depth: 0` (allowed by `Field(ge=0)`, schema.py:158/206) as
  root-files-only). Pure functions, unit-tested. Also
  `UNLIMITED_SCAN_DEPTH = 2^31 - 1` — the ∞ sentinel, a plain integer
  everywhere (UI state, request, core all stay `number`/`int` — no type
  changes anywhere).
- `components/SearchBar.tsx`: props `recursive`/`onRecursiveChange` →
  `depth`/`onDepthChange`, plus a new config-depth prop; replace the
  checkbox block (lines 171–181) with a
  native `<select>` labeled **Depth** (options from
  `buildDepthOptions(configDepth)` — 1..max(configDepth, 25) — plus an
  "∞ (unlimited)" entry mapped to the
  sentinel; the select maps `UNLIMITED_SCAN_DEPTH` state to the ∞ option),
  same spot, always visible, wrapped in the existing Tooltip pattern
  (text e.g. "Scan depth — 1: selected directory only; N: up to N levels;
  ∞: unlimited").
  Labels stay hardcoded English like their neighbors (no i18n layer here).
- `App.tsx`: state `depth: number` (initial 10 until the first payload
  arrives — my call; the ∞ pick stores the sentinel, config-derived values
  are always finite so the sync sites need no ∞ handling);
  `getScanParams` (line 170) sends `max_depth: depth`; **every**
  recursive state site maps to depth (complete list from the builder check):
  state init (72), barcode apply (213), config syncs
  `setRecursive(cfg.recursive_search)` →
  `setDepth(clampDepth(cfg.max_search_depth))` (308, 325, 357, 367, 421,
  440, 454 — initial load, directory change, config reload/editor save,
  odoc/config-drop paths), payload sites (508, 521, 600, 620, 784, 792),
  `handleRecursiveToggle` (582) → toggle between `1` and
  `clampDepth(cfg.max_search_depth)` (same off ↔ on-with-config-depth
  semantics as today), `handleDisableRecursive` (616-623) → `setDepth(1)`,
  which feeds FileListTable's empty-state action (560/584) and the command
  catalog (`useAppCommands.ts:242-246`, "Turn off recursive" palette entry —
  label/rename left to the plan).
- `api/client.ts` `executeScan` (lines ~349–365): params `{directory?,
  extension, filter_text, max_depth: number}`.
- `api/types.ts`: remove `recursive_search` (line 16); add
  `max_search_depth: number` to the config payload type.
- `hooks/useScanController.ts`: `ScanParams.recursive` → `max_depth`; the
  deferred-rescan debounce triggers on depth change (same path as the
  recursive toggle today, comment at ~306).
- `hooks/useBarcodeMode.ts` (lines 85–95): barcode payloads carry a
  `recursive` boolean (not URL params — the issue body said URL params, that
  was wrong and is corrected here). Mapping: `vals.recursive === false` →
  depth 1; `vals.recursive === true` → the config payload's
  `max_search_depth` (matches today's checkbox-on + config-depth semantics);
  absent → keep the current depth. **My call** — flagged in case the user
  reads it differently.
- `hooks/useGlobalShortcuts.ts`: deps list `recursive` → `depth` (lines 18,
  108).

### `recursive_search` deprecation

- Parse tolerance: schema models keep the field (default `None`); old files
  load. The **web UI stops reading it** (no checkbox left to initialize).
  The **scanner fallback stays functional this release**:
  `_resolve_scan_config` (scanner.py:139-140) keeps honoring
  `active.recursive_search` when no override arrives — the CLI headless path
  (`app.py:492`) depends on it for recursion and `max_search_depth` cannot
  substitute there. Net: warn-but-honored; the pinned test
  `test_machine_entry_recursive_search_beats_param_without_override`
  (`tests/core/processing/test_scanner.py:660`) survives. Removing the
  fallback in a future release needs a CLI recursion plan first (out of
  scope; ledger note).
- Warnings: a `logger.warning` at load when the key is present
  (defaults or any `configs[]` entry — `src/profiles/core/config/reader.py`
  or `loader.py`), and a deprecation entry in
  `collect_config_issues` (`src/profiles/core/config/diagnostics.py`) so the
  config editor shows it as a warning pointing to `max_search_depth`.
  `collect_config_issues` entries already carry a `severity` field
  (diagnostics.py:26-63) and the web `ValidationIssue` type already accepts
  `"warning"` (types.ts:34-37) — the deprecation entry is appended as a
  plain warning; no new machinery, no `ConfigError` change.
- Starter template (`src/profiles/core/config/template.py`): remove
  `recursive_search: false` (line 123) and update the comment blocks
  (lines 97, 109, 353, 391) to document `max_search_depth` as the sole
  depth control.
- Docs: mark deprecated in **both tables of both language variants** —
  `docs/configuration-profile.en.md` (defaults table line 68, per-station
  table line 146) and `docs/configuration-profile.fr.md` (mirror) — pointing
  to `max_search_depth`; update examples (EN lines 92, 409) and sweep
  checkbox references (`grep -rin "recursive" docs/`, incl. FAQ line 674).

### Tests

- Python (pytest): override precedence for `max_depth_override` (mirror the
  `recursive_override` tests); depth↔`scan_directory` level-accounting
  fixture (3-level tree; pins `max_depth = depth` per decision 6 — depth 2
  scans two levels below the root; covers config `max_search_depth: 0` →
  UI depth 1, root-only); `ScanRequest` derivation incl. legacy-only and
  neither-field (→ `True`) cases; `/api/config` payload exposes resolved
  `max_search_depth` and no `recursive_search`; deprecation warnings (loader
  log + diagnostics); the scanner `recursive_search` fallback test survives
  unchanged (CLI path — see deprecation section); unbounded sentinel (fixture
  tree ~30 levels: ∞ walks past 25); watch-probe boundary honors the picked
  depth, incl. ∞.
- Web (vitest, `src/profiles/web`): `scanDefaults` (dynamic options list:
  config 10 → 1..25, config 40 → 1..40 with 40 re-selectable, config 0 →
  1..25; `clampDepth` floors only); SearchBar (renders the option list and
  the ∞ entry, fires `onDepthChange`); `client.test.ts`
  (body sends `max_depth`); `useBarcodeMode` (recursive mapping);
  App-level init/sync (depth from payload, config 40 stays 40).
- Sync `tests/AGENTS.md` (1:1 test-tree rule) and `AGENTS.md` structure
  section only if the tree actually changes (no new modules expected).
- Rebuild `web/dist` and commit it, per current repo practice
  (see `build(web)` commits, e.g. 2aad198).

## Constraints

- Layer boundaries per AGENTS.md: core stays UI-free and pure where
  possible; server delegates to core; web delegates to server.
- Quality gates: `ruff format`/`ruff check`, pylint > 8.0, pyright clean,
  pytest coverage > 85%, web suite green.
- Issue #240 (with its Decisions section) is the spec of record; this
  document refines it, correcting the URL-param touchpoint (barcode payload,
  not URL) discovered during recon.

## Calls I made (user may veto while reading)

1. Server computes the payload depth via `effective_search_boundary` (reuse
   over re-implementation).
2. `ScanRequest` keeps a legacy `recursive` field; `max_depth` takes
   precedence when both arrive.
3. Core threads `max_depth_override` mirroring `recursive_override`.
4. Barcode `recursive=true` maps to the config payload depth (not "keep
   current depth").
5. Deprecation surfaces via `collect_config_issues` (severity `"warning"`,
   machinery already exists) + loader `logger.warning`.
6. App's pre-payload initial depth state is 10.
7. API `max_depth` validated ≥ 1 with no upper bound (cap is UI-side).
8. A scan request with neither `max_depth` nor `recursive` defaults to
   recursive `True` (today's absence meaning).
9. Recursive toggles map: `handleRecursiveToggle` → 1 ↔ config depth;
   disable/palette "Turn off recursive" → depth 1.
10. "∞" is a finite sentinel depth (`2^31-1`) rather than new core
    semantics; the watch probe matches the picked depth via an optional
    `effective_search_boundary` pass-through.

## Left to the builder

- Exact `<select>` styling/width to match adjacent SearchBar controls.
- Whether `effective_search_boundary` gets re-exported from
  `profiles.core` or the server imports the subpackage directly.
- Placement of new tests per `tests/AGENTS.md` conventions.
- Completeness of the docs sweep (`grep -rin "recursive" docs/`).

## Builder check (2026-11-27)

A fresh reviewer spot-checked every file/line anchor and named function in
this document against the repo and issue #240. Four findings, all resolved
without new user input:

1. **Off-by-one in the original decision 6** — resolved to the
   issue-of-record reading: scanner `max_depth = depth`, config number
   passes through unchanged, today's checked-checkbox behavior preserved
   (see decision 6).
2. **`recursive_search`'s scanner fallback is live for CLI headless** — the
   original "no consumer" claim was wrong; the fallback stays this release,
   warn-but-honored (see deprecation section).
3. **Watch-mode re-target must consume the derived recursive** — stated
   explicitly in the server section.
4. **Neither-field request case** — pinned to today's absence meaning
   (`True`).

Minor findings folded in: severity machinery already exists (no new code),
complete recursive-state site list for `App.tsx`/palette, anchor fixes,
`max_search_depth: 0` fixture case.

Post-check user amendment (2026-11-27): the "∞ (unlimited)" entry was added
after the check ran. It introduces no new core semantics — the sentinel rides
the existing config-depth path, and the only code touch beyond the UI is the
watch-probe pass-through (which also fixes the probe-vs-pick mismatch for any
picked depth). No re-review needed.

Second post-check amendment (2026-11-27): the fixed 25 cap became **dynamic**
— max(configured depth, 25) — per user ruling, so the configured value is
never clamped away. This supersedes the original global-constant-cap
preference; the constant remains as the cap's floor (`MIN_UI_SCAN_CAP`).
