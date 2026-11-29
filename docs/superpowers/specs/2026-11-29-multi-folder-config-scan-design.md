# Multi-Folder Machine-Config Scan — Design

> Brainstorm 2026-11-29. Selecting a per-machine configuration in the
> Directory field scans **all** its `scan:` folders in one merged pass.
> Status: design written, builder check done (2026-11-29) — the two
> open questions it raised are settled as maintainer-default calls
> (see "Reviewer Calls"); awaiting approval.

## Intent and Why

`docs/configuration-profile.en.md` has always promised that a config's
`scan` key accepts a **string or an array** — one machine may declare
several scan folders. The core honors the promise more than the product
does:

- `scan_and_process(directories: Sequence[str] | str, …)` accepts a list
  and **deduplicates across roots by resolved absolute path**
  (`_run_scan_pipeline`, `scanner.py:341-344`; `_register_abs_path`,
  `scanner.py:230` — the dedup exists precisely for "multi-root
  over-lapped scans").
- `get_directory_combobox_values` / `DirectoryEntry`
  (`core/config/service.py:22-35, 231-301`) model labeled combobox
  entries where a config group carries all its scan paths — a Tkinter-era
  API whose last consumer was deleted in `5d58eb5`; today only tests use
  it.

Everything downstream of the core is single-folder: `GET /api/config`
returns a flat `directories: string[]` (`routes/config.py:103,138` via
`get_unique_directories`), the web combobox renders plain strings
(`EditableCombobox.tsx:9`), `POST /api/scan` passes one directory
(`routes/scan.py:159`), `ServerState.active_directory` is one `Path`
(`state.py:46`), and `DirectoryWatcher` polls one root
(`processing/watcher.py:116-127`). `POST /api/config/select-directory`
rejects anything that is not an existing directory — including a config
name (`routes/config.py:573-581`).

So a multi-folder machine config is unusable as documented: each folder
is reachable individually, but the folders can never be scanned
together, and the config itself never appears in the UI. This feature
closes that gap.

## Decided by the User (2026-11-29)

1. **Merged single results list.** Selecting a config with N folders
   produces one list from all N folders scanned together — not
   folder-by-folder sub-lists, not a second picking step.
2. **Same-named files: tooltip/properties only.** The File column keeps
   today's per-root relative display paths; collisions (e.g.
   `station1/test1.lnk` vs `Shared/test1.lnk`) are disambiguated by the
   existing tooltip/File-Properties full path. No auto-prefixing.
3. **Watch all folders from day one.** A multi-folder selection watches
   every folder; any change triggers a merged rescan. Not deferred to
   the #223 watch redesign.
4. **Startup lands on the config entry.** When this machine auto-matches
   a multi-folder config, the Directory field starts on that config's
   group entry (merged), not on the first folder. (From the playback —
   not corrected.)
5. **Individual folder entries stay selectable.** Group entry and
   per-folder entries coexist; picking a folder scans just that folder,
   exactly as today.

## Goals

- Selecting a config whose `scan` list has **more than one** non-empty
  path scans all of them in one pass; the core's cross-root dedup makes
  overlapping folders safe (a file present twice appears once).
- Config-derived behavior is identical whether the group or one of its
  folders is selected: extensions, filters, row colors, exclusions,
  depth, launch hooks — `find_active_config`
  (`core/config/service.py:38-72`) already resolves a config **by name**,
  so the group selection rides the same resolution.
- Watch mode covers every folder of the selection.
- **No new YAML keys.** The feature exercises the documented `scan`
  array; docs change only where they describe the Directory field.

## Non-goals

- CLI/headless selection semantics: they resolve to concrete paths today
  (`choose_active_directory`, `launch/`) and stay as they are.
- Arbitrary folder subsets: no cherry-picking 2 of 3 folders. Selection
  is either the whole group or one folder.
- No multi-select UI, no scan-combination syntax, no new config keys.
- The #223 watch redesign stays a separate effort (see the constraint
  at the end).

## Anti-goals (what would make this a failure)

- **Silent failures.** A folder inside a selected group that is missing
  or unreachable must surface as a scan warning naming it — never vanish,
  never block the scan of the folders that do exist.
- **Regressing single-folder scans.** Every existing flow (typed path,
  browse-picked folder, deferred commit per #121, initial load, config
  load/drop, odoc handoff) must behave byte-identically when the
  selection resolves to a single folder.
- **Combobox regressions.** Filtering-as-you-type and Enter/blur commit
  semantics of `EditableCombobox` are untouched by the labeling change.

## Decided Design

### Core — selection model (`profiles/core/config/service.py`)

- Repurpose `DirectoryEntry` as the web payload's entry type: `label`,
  `paths` (drop or keep `icon` — see Left to the builder). The web server
  switches from `get_unique_directories` (flat strings) to a labeled
  entry list from `get_directory_combobox_values`.
- Entry composition (order preserved):
  1. `search_dir` as a single-path entry, if set — unchanged;
  2. **one group entry per config whose `scan` list has more than one
     non-empty path** — label = the config's name (every config has one:
     the YAML key, `reader.py:242`);
  3. remaining individual scan paths as single-path entries, deduped —
     unchanged.
  Single-folder configs get no group entry (their folder entry already
  covers them); typing their name still resolves, because
  `find_active_config` matches names.
- **Startup resolution gains a group branch.** When the hostname-matched
  config (via `select_active_configuration`) has more than one scan
  path, the initial selection is the **config name** (the group), not
  `scan[0]`. This touches `auto_select_directory`
  (`service.py:150-172`), `choose_active_directory`
  (`service.py:175-207` — currently returns `Path | None`), and the
  server's `_choose_active_directory` fallbacks
  (`routes/config.py:108-115, 152-164`). The selection value widens from
  "a path" to "**a config name or a path**"; the core exposes that
  choice explicitly (new selection type or parallel function — shape
  left to the plan, but it must be core API, not a server-side hack,
  per the layering rules). Fallback when the matched group's folders are
  all missing on disk: fall through to today's behavior (first existing
  scan dir of any config → `search_dir`), never select an empty group.

### Core — scan pipeline

No change. `scan_and_process` / `scan_and_process_dynamic` already take
`Sequence[str]` and dedup across roots. The design **pins** this behavior
with tests (today it has none): multi-root scan, overlap dedup, display
path stays relative to each file's own root.

### Server — selection state and endpoints (`profiles/server`)

- `ServerState`'s active selection generalizes from
  `active_directory: Path | None` (`state.py:46`) to a selection that is
  either a single path or a config group. Modeling (value object vs
  `active_directory` + `active_config_name`) is left to the plan, under
  one constraint: **scan, watch, SSE status, and the config response must
  all derive from the same selection** — no endpoint re-deriving it
  differently.
- `POST /api/config/select-directory` accepts a **config name**:
  resolve via `find_active_config` (names first, then scan paths —
  already implemented); a name whose config has N>1 scan paths selects
  the group; an unknown name that is not an existing path still 400s.
  Response unchanged in shape (`_config_response`).
- `POST /api/scan`: resolve the selection to a **root list** (group →
  its scan paths; single path → `[path]`). Missing roots are skipped
  and reported in the response's `warning` (the #121-style channel)
  listing them; **400 only when no root exists**. The scanned set and
  dedup are the pipeline's own. The warning reuses the existing channel
  and its current client behavior unchanged — including the
  error-severity toast — honesty over cosmetics; severity plumbing is
  out of scope (reviewer note, settled 2026-11-29).
- **Filesystem-path consumers resolve groups to a primary path.** The
  header's "Open active directory in OS file manager" and "Open in
  terminal", "Go to parent directory", and the two config-authoring
  endpoints (`POST /api/config/create` writing `search_dir`,
  `POST /api/config/template`'s `{cwd}`) all need a real directory. With
  a group selected they use the **first existing root of the group**
  (parent-of-group = that root's parent). `ServerState` exposes one
  primary-path accessor implementing this rule so all consumers share
  it — no endpoint writes a group name where a path belongs.
- `GET /api/config` adds the labeled `directory_entries` (the
  `DirectoryEntry` list) **alongside** the existing `directories:
  string[]`, which stays (older cached dist builds behind the service
  worker and the initial-dir fallback still read it).
- Scan status SSE payload (`routes/scan.py:520-532`) reports the group
  label when a group is selected — "production (3 folders)" style — so
  the status strip (#152 progress) reads naturally. #152 progress
  semantics are untouched: same pipeline, same progress counting.

### Server — watch (multi-root composition)

- **One watcher instance per existing root**, composed at the server
  layer (`ServerState` holds the set; creation/destruction mirrors
  `_start_watcher`'s current lifecycle, `routes/scan.py:241-304`). This
  sits **above** whatever `DirectoryWatcher` is: the current shipped one
  today, the #223 redesign tomorrow. The composition layer is the design.
- Any root's `on_change` fires **one** merged rescan of all roots,
  through the same notification path the single watcher uses today
  (debounce semantics per watcher instance; two roots changing within
  the debounce window coalesce into one rescan because the rescan itself
  is the same guarded `POST /api/scan` path).
- **A dead root degrades, it doesn't kill.** With N>1 roots, one root
  erroring (ENOENT, share down) removes that root from the watched set,
  surfaces its message via the existing `watch_error` channel, and the
  other roots keep watching. With exactly one root, behavior is today's:
  watcher stops, error surfaces, clients un-toggle.
- **Enable-time gaps (reviewer Q2, maintainer-default call):** enabling
  watch on a group starts watchers only on the roots that exist, and the
  enable response + status payload name the skipped folders — never a
  silent skip. When **no** root of the selection exists, enable returns
  `watching: false` with a `watch_error` message naming the folders (no
  HTTP error), riding the client's existing toast-once/un-toggle path.
  Single-folder selections keep the shipped enable-then-error behavior
  byte-for-byte.
- Retarget policy extends the ruled one (watch-mode design, builder Q2):
  a scan that changes the selection replaces the watcher set with the
  new selection's roots (re-baselined, no false triggers).
- The status payload's `interval_s` reports the **slowest** active
  root's cadence — honest worst-case detection latency in one number.

### Web client (`src/profiles/web`)

- `EditableCombobox` renders labeled options; its `optionLabel` hook
  (already present, `EditableCombobox.tsx:36`) dresses group rows as
  `📁 <name> — N folders` while the **value** stays the round-trippable
  string (the config name, or the path) that `select-directory` accepts.
  Single-path entries keep today's rendering.
- `App.tsx` handlers (`handleDirectoryChange`, `handleDirectoryPicked`,
  `initializeFromConfig`, `handleConfigLoaded`) need no flow change:
  they already pass the committed string to `selectDirectory` and re-scan
  — a group name flows through the same path. The directory **options**
  source switches to `directory_entries`.
- File list, tooltip, and File Properties are untouched (user decision 2):
  `display_path` stays per-root relative, full path already available on
  hover/properties.
- `DirectoryPickerModal` (OS browse) is unchanged — arbitrary folders
  only, no group awareness.

### Docs

- `docs/configuration-profile.en.md`: wherever the Directory field /
  `search_dir` behavior is described (the `defaults` table entry and any
  combobox prose), document that a config with multiple `scan` folders
  appears as a selectable group entry that scans them together, plus the
  missing-folder warning behavior. Same for the French twin
  `configuration-profile.fr.md`.
- `docs/superpowers/specs/2026-11-26-watch-mode-design.md` gains a
  cross-reference note: multi-root watch composition landed first (this
  design); the redesign must preserve it.

## Tests (direction)

- **Core (pytest):** combobox entry composition (group only when >1
  non-empty path; ordering; dedup; label = config name); startup
  resolution for a multi-folder hostname match (group name selected);
  fall-through when the matched group's folders are all missing; scanner
  multi-root dedup pin (overlap → one row); display-path per-root
  relativity pin.
- **Server (pytest):** select-directory with a config name (group) and
  with a single-folder config name; scan group with partial missing
  roots → count + warning naming them; scan group with no existing
  roots → 400; SSE status label for a group; watcher set
  start/replace/stop across a selection change; dead-root degradation
  keeps other roots watched; primary-path accessor (first existing root
  wins; parent-of-group; all-missing fallback); watch-enable with
  partial missing roots (skipped ones named, others watched) and with
  zero existing roots (`watching: false` + message, no 400); config
  create/template with a group selected write a real path, not the
  group name.
- **Web (vitest):** combobox renders labeled group rows while committing
  the bare name value; App.tsx group selection round-trip (pick →
  select-directory → scan) reuses existing handlers; status strip shows
  the group label.

## Left to the Builder

- Exact `ServerState` selection modeling and whether `DirectoryEntry`
  keeps its `icon` field or gains a `kind: "group" | "path"` discriminant
  (the web needs the distinction; a string icon is a legacy accident).
- The core API shape for the widened startup selection (new type vs
  parallel function vs widening `choose_active_directory`) — must live
  in `profiles/core`, keep `AGENTS.md`'s public-surface rule, and update
  `AGENTS.md`/`tests/AGENTS.md` trees if a module appears.
- Watcher-set bookkeeping details (keying by root, replace-on-retarget
  atomicity, `watch_seq`/lock reuse).
- SSE payload field naming for the group label; back-compat for clients
  that read `directory` today.
- Whether `POST /api/scan` with an explicit `payload.directory` that is
  a config name selects the group too (recommended: yes — same
  resolution as select-directory; keeps barcode and watch-triggered
  scans coherent).

## Reviewer Calls (builder check 2026-11-29)

The builder check verified the document against the sources (all line
references, resolution order, dedup behavior, no non-test consumers of
`DirectoryEntry`, shipped watch-client tolerance of
`watching: true` + `watch_error`) and raised two questions the
maintainer did not answer at review time; both are settled as
**maintainer-default calls, vetoable**:

1. **Groups resolve to a primary path for filesystem consumers** —
   first existing root (options considered: disable the actions while a
   group is selected — rejected as hostile to the always-working
   toolbar; fall back to the last concrete path — rejected as
   surprising). Woven into the server section above.
2. **Watch-enable watches what exists and names what's missing**;
   zero-existing → `watching: false` + message, no HTTP error
   (options considered: mirror the scan rule with a 400 — rejected to
   keep the shipped single-directory enable-then-error analogy intact).
   Woven into the watch section above.
3. *(Minor, also settled)* the partial-scan missing-root warning keeps
   the existing channel and its error-severity toast as-is.

## Constraint on the Watch-Mode Redesign (#223)

`2026-11-26-watch-mode-design.md` rules a single-root `DirectoryWatcher`
with adaptive cadence and a retarget policy. This design composes **N**
such watchers at the server layer; it must not be bundled into #223, and
#223's implementation must preserve the composition (its retarget policy
becomes "replace the watcher set with the new selection's roots").
Sequencing is free: the composition works over the current shipped
watcher and over the redesigned one alike.
