# Scan Depth Dropdown (#240) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Replace the SearchBar Recursive checkbox with a Depth dropdown (1..max(configured depth, 25) + ∞), session-only, deprecating `recursive_search`.

**Architecture:** The picked depth rides the existing scan pipeline as a new `max_depth_override` threaded through the scanner (mirroring `recursive_override`); the server derives `recursive = depth > 1`, exposes the config-resolved depth in `GET /api/config`, and re-targets the watch probe with the picked depth. The web UI stores depth as a plain number (∞ = sentinel integer) and maps barcode `recursive` values via a pure helper.

**Tech Stack:** Python 3 / FastAPI / Pydantic (server+core); React + TypeScript + vitest (web); pytest + ruff + pylint + pyright (gates); uv.

**Spec:** `docs/superpowers/specs/2026-11-27-scan-depth-dropdown-design.md` (read it first — it carries the rulings and the two post-check amendments).

## Global Constraints

- Depth semantics (decision 6): **depth 1 = selected directory only; depth N > 1 = N directory levels below the selected directory** (scanner `max_depth = N`); ∞ = unlimited. Config number and UI number are the same unit — never convert, never clamp the configured value above.
- Constants (exact values): `MIN_UI_SCAN_CAP = 25`, `UNLIMITED_SCAN_DEPTH = 2147483647` (2^31−1, `src/profiles/web/src/utils/scanDefaults.ts`); existing `DEFAULT_MAX_SEARCH_DEPTH = 10` (`src/profiles/utils/file_utils.py:27`).
- Session-only: nothing ever writes depth back to the `.profiles` file.
- `recursive_search`: deprecated, **warn-but-honored** — the scanner fallback (`scanner.py:139-140`) stays functional this release (CLI headless depends on it); only the web UI stops reading it.
- API `max_depth`: `Field(ge=1)`, **no upper bound** (the cap is UI-side).
- Layer boundaries per AGENTS.md: core UI-free; server delegates to core; presentation delegates. Type hints + docstrings on all new public functions.
- Quality gates: `ruff format` + `ruff check` clean, pylint > 8.0, pyright clean, pytest coverage > 85%, web vitest suite green.
- `tests/AGENTS.md` / `AGENTS.md` structure sections: updated in the same commit ONLY if the test/source tree changes (this plan extends existing files — verify, don't edit).
- Every Python test run: `uv run pytest <path> -v` from the repo root. Every web test run: `npx vitest run <path>` from `src/profiles/web/`.

## Review Focus

Failure modes the spec implies but daily use will hit first — each is pinned by a named test in its owning task:

1. **Off-by-one depth semantics** — a user picks 2 and expects the selected directory plus 2 levels below it, never 1 or 3. Pinned: `test_depth_n_scans_n_levels_below_root` (Task 1), `test_max_depth_two_scans_two_levels` (Task 2).
2. **Watch re-target churn / root-only probe** — a depth-only scan must update the watcher (never leave it `None`-intent) and the probe must match the picked depth. Pinned: `test_scan_records_watch_depth_and_recursion` (Task 2).
3. **Stale cached front-end** — a service-worker-cached old bundle sending legacy `recursive` or neither field must scan exactly as today, never error. Pinned: `test_legacy_recursive_false_root_only`, `test_no_fields_defaults_recursive` (Task 2).
4. **Config `max_search_depth: 0`** — root-files-only must be preserved: dropdown shows 1, scan stays root-only, never a 25-deep scan. Pinned: `test_build_depth_options_config_zero` + `test_clamp_depth_floors_at_one` (Task 5).
5. **Old `.profiles` files with `recursive_search`** — must load with a warning and behave unchanged, never fail. Pinned: `test_load_warns_but_parses_recursive_search` (Task 4).

---

### Task 1: Core — thread `max_depth_override` through the scanner

**Files:**
- Modify: `src/profiles/core/processing/scanner.py` (`_resolve_scan_config` :121, `effective_search_boundary` :163, `_iter_directory_files` :232, `_scan_and_filter` :274, `_run_scan_pipeline` :446, `scan_and_process` :590, `scan_and_process_dynamic` :640)
- Test: `tests/core/processing/test_scanner.py` (extend; mirror the existing `recursive_override` tests' fixture style)

**Interfaces:**
- Consumes: existing `_resolve_scan_config` precedence chain and `DEFAULT_MAX_SEARCH_DEPTH` (`src/profiles/utils/file_utils.py:27`).
- Produces (used by Tasks 2–3): every function above gains `max_depth_override: int | None = None` (keyword-only, after `recursive_override`); `_resolve_scan_config` precedence: `max_depth_override` → `active.max_search_depth` → `config.max_search_depth` → `DEFAULT_MAX_SEARCH_DEPTH`.

- [ ] **Step 1: Write the failing tests** in `tests/core/processing/test_scanner.py`

Fixture (module-level helper or reuse an existing one): tree `root/{f1.mttl, l1/{f2.mttl, l2/{f3.mttl, l3/{f4.mttl}}}}`.

```python
def test_depth_n_scans_n_levels_below_root(tmp_path):
    """Depth N = N levels below the root: 2 → levels 1+2, never level 3."""
    cfg = AppConfig(search_dir=str(tmp_path), max_search_depth=10)
    files = scan_and_process(str(tmp_path), recursive=True, config=cfg, max_depth_override=2)
    assert {f.filename for f in files} == {"f1.mttl", "l1/f2.mttl", "l1/l2/f3.mttl"}


def test_max_depth_override_beats_config(tmp_path):
    cfg = AppConfig(search_dir=str(tmp_path), max_search_depth=3)
    files = scan_and_process(str(tmp_path), recursive=True, config=cfg, max_depth_override=1)
    assert {f.filename for f in files} == {"f1.mttl", "l1/f2.mttl"}


def test_max_depth_override_none_uses_config_chain(tmp_path):
    cfg = AppConfig(search_dir=str(tmp_path), max_search_depth=2)
    files = scan_and_process(str(tmp_path), recursive=True, config=cfg)
    assert {f.filename for f in files} == {"f1.mttl", "l1/f2.mttl", "l1/l2/f3.mttl"}


def test_effective_search_boundary_honors_max_depth_override(tmp_path):
    cfg = AppConfig(search_dir=str(tmp_path), max_search_depth=5)
    depth, excludes = effective_search_boundary(
        str(tmp_path), cfg, recursive=True, max_depth_override=2
    )
    assert depth == 2
    nonrec_depth, _ = effective_search_boundary(
        str(tmp_path), cfg, recursive=False, max_depth_override=2
    )
    assert nonrec_depth == 0  # non-recursive still forces root-only (existing contract)
```

- [ ] **Step 2: Run to verify they fail**

Run: `uv run pytest tests/core/processing/test_scanner.py -v -k "depth_n_scans or max_depth_override or boundary_honors"`
Expected: FAIL with `TypeError: ... unexpected keyword argument 'max_depth_override'`

- [ ] **Step 3: Implement** in `src/profiles/core/processing/scanner.py`

Add `max_depth_override: int | None = None` to the 7 signatures listed above, threading it down exactly like `recursive_override` (`_run_scan_pipeline` → `_scan_and_filter` → `_iter_directory_files` → `_resolve_scan_config`). In `_resolve_scan_config` the depth chain becomes:

```python
eff_depth = (
    max_depth_override
    if max_depth_override is not None
    else (
        active.max_search_depth
        if (active and active.max_search_depth is not None)
        else (config.max_search_depth if config else DEFAULT_MAX_SEARCH_DEPTH)
    )
)
```

`effective_search_boundary` passes it through and keeps forcing `0` when `recursive=False`. Docstring each new kwarg: "Explicit depth override; None = defer to config-entry/config/default precedence."

- [ ] **Step 4: Run to verify they pass**

Run: `uv run pytest tests/core/processing/test_scanner.py -v`
Expected: PASS — including the pre-existing recursive_override suite, unchanged.

- [ ] **Step 5: Commit**

```bash
git add src/profiles/core/processing/scanner.py tests/core/processing/test_scanner.py
git commit -m "feat(core): max_depth_override threads through the scan pipeline (#240)"
```

---

### Task 2: Server — depth in `POST /api/scan`, derivation, watch re-target

**Files:**
- Modify: `src/profiles/server/routes/scan.py` (`ScanRequest` :38-42, `execute_scan` :46-135, `_start_watcher` :192-248)
- Modify: `src/profiles/server/state.py:77` (add field next to `watch_recursive`)
- Test: `tests/server/routes/test_scan.py`, `tests/server/routes/test_scan_watch.py` (extend; mirror existing client/fixtures)

**Interfaces:**
- Consumes: Task 1's `max_depth_override` on `scan_and_process_dynamic` and `effective_search_boundary`.
- Produces: `ScanRequest{directory="", extension="", filter_text="", recursive: bool | None = None, max_depth: int | None = Field(default=None, ge=1)}`; `ServerState.watch_max_depth: int | None = None`; `_start_watcher(state, *, recursive: bool, max_depth_override: int | None = None)`.

- [ ] **Step 1: Write the failing tests** (fixture: the same 4-level tree as Task 1, served by the app test client; config loaded via the existing test fixtures in each file)

```python
def test_max_depth_one_scans_root_only(...):   # POST /api/scan {"directory": root, "max_depth": 1}
    assert body["count"] == 1                  # root files only

def test_max_depth_two_scans_two_levels(...):  # {"max_depth": 2}
    assert body["count"] == 3                  # root + l1 + l2

def test_legacy_recursive_false_root_only(...):        # {"recursive": False}
    assert body["count"] == 1

def test_no_fields_defaults_recursive(...):            # {} — stale-client case
    assert body["count"] == 4                          # recursive, config-less default depth 10

def test_scan_records_watch_depth_and_recursion(...):  # after {"max_depth": 1}
    assert state.watch_recursive is False
    assert state.watch_max_depth == 1

def test_legacy_scan_leaves_watch_depth_none(...):     # after {"recursive": False}
    assert state.watch_recursive is False
    assert state.watch_max_depth is None

def test_depth_change_retargets_watcher(...):          # scan {"max_depth": 1} then {"max_depth": 3}
    assert state.watch_max_depth == 3                  # intent changed → re-target, probe follows the pick
```

- [ ] **Step 2: Run to verify they fail**

Run: `uv run pytest tests/server/routes/test_scan.py tests/server/routes/test_scan_watch.py -v -k "max_depth or no_fields or legacy"`
Expected: FAIL — Pydantic v2 ignores the unknown `max_depth` field, so counts don't match (e.g. `test_max_depth_one_scans_root_only` scans everything).

- [ ] **Step 3: Implement** in `src/profiles/server/routes/scan.py`

`ScanRequest`: `recursive: bool | None = None`, `max_depth: int | None = Field(default=None, ge=1)`. Top of `execute_scan`, one derivation before any use:

```python
if payload.max_depth is not None:
    eff_recursive = payload.max_depth > 1
    max_depth_override: int | None = payload.max_depth
elif payload.recursive is not None:
    eff_recursive = payload.recursive
    max_depth_override = None
else:
    eff_recursive = True  # today's absence meaning (Pydantic default was True)
    max_depth_override = None
```

Watch block (:77-90): `same_watch_target` additionally compares `payload.max_depth == state.watch_max_depth`; store `state.watch_recursive = eff_recursive` and `state.watch_max_depth = payload.max_depth`; `_start_watcher(state, recursive=eff_recursive, max_depth_override=max_depth_override)`. Update the block's comment: the derived intent (not raw `payload.recursive`) feeds it.

Scan call (:115-129): pass `recursive=eff_recursive, recursive_override=eff_recursive, max_depth_override=max_depth_override`; refresh the precedence comment (explicit depth wins over the config chain for this scan).

`_start_watcher`: new kwarg `max_depth_override: int | None = None`, passed to `scanner.effective_search_boundary(str(directory), state.config, recursive=recursive, max_depth_override=max_depth_override)` so the probe samples the depth the scan walks.

`state.py`: add `watch_max_depth: int | None = None` beside `watch_recursive` (:77) with a one-line comment. Do NOT touch `WatchRequest`/`/watch` (enable keeps today's semantics; the next scan re-targets — note this in the `WatchRequest` docstring).

- [ ] **Step 4: Run to verify they pass**

Run: `uv run pytest tests/server/routes/test_scan.py tests/server/routes/test_scan_watch.py tests/server/routes/test_scan_find_path.py -v`
Expected: PASS (find-path suite guards the results endpoint the wiring touches indirectly).

- [ ] **Step 5: Commit**

```bash
git add src/profiles/server/routes/scan.py src/profiles/server/state.py tests/server/routes/test_scan.py tests/server/routes/test_scan_watch.py
git commit -m "feat(server): scan request carries max_depth; watcher re-targets with picked depth (#240)"
```

---

### Task 3: Server — config payload exposes the resolved depth

**Files:**
- Modify: `src/profiles/server/routes/config.py` (imports :1-22, payload dict :125-142)
- Test: `tests/server/routes/test_config.py` (extend)

**Interfaces:**
- Consumes: Task 1's `effective_search_boundary`.
- Produces: `GET /api/config` payload key `max_search_depth: int` (resolved for `state.active_directory`); `recursive_search` key removed.

- [ ] **Step 1: Write the failing tests** in `tests/server/routes/test_config.py` (mirror the file's existing payload tests)

```python
def test_config_payload_exposes_resolved_depth(...):
    # config with defaults.max_search_depth = 7
    assert body["max_search_depth"] == 7
    assert "recursive_search" not in body

def test_config_payload_per_station_depth(...):
    # machine config matching the active directory with max_search_depth = 4
    assert body["max_search_depth"] == 4
```

- [ ] **Step 2: Run to verify they fail**

Run: `uv run pytest tests/server/routes/test_config.py -v -k "payload"`
Expected: FAIL — `KeyError: 'max_search_depth'`.

- [ ] **Step 3: Implement** in `src/profiles/server/routes/config.py`

Import `from profiles.core.processing import scanner` (same style as the scan route). In the payload builder (:119-142), after the existing `active_config` resolution (:122):

```python
eff_depth, _ = scanner.effective_search_boundary(str(state.active_directory), cfg, recursive=True)
```

Replace line 129 (`"recursive_search": bool(cfg.recursive_search),`) with `"max_search_depth": eff_depth,`.

- [ ] **Step 4: Run to verify they pass**

Run: `uv run pytest tests/server/routes/test_config.py tests/server/routes/test_config_reload.py tests/server/routes/test_config_load.py -v`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add src/profiles/server/routes/config.py tests/server/routes/test_config.py
git commit -m "feat(server): /api/config exposes resolved max_search_depth, drops recursive_search (#240)"
```

---

### Task 4: Deprecate `recursive_search` — warnings + template scrub

**Files:**
- Modify: `src/profiles/core/config/reader.py` (helper + call in `load()` :112 and `from_content()` :66)
- Modify: `src/profiles/core/config/diagnostics.py` (:47-63, before `return issues`)
- Modify: `src/profiles/core/config/template.py` (comment block ~:97-98, key :123, per-config comment ~:353, example ~:391)
- Test: `tests/core/config/test_diagnostics.py`, `tests/core/config/test_loader.py`, `tests/core/config/test_template.py` (extend)

**Interfaces:**
- Produces: `collect_config_issues` appends `{"severity": "warning", "message": ...}` entries; reader logs `logger.warning(...)` when the key is present. Scanner fallback untouched (Task 1 preserved it) — **warn-but-honored**.

- [ ] **Step 1: Write the failing tests**

```python
# test_diagnostics.py
def test_deprecation_warning_for_defaults():
    issues = collect_config_issues("defaults:\n  recursive_search: true\n")
    assert {
        "severity": "warning",
        "message": "defaults: recursive_search is deprecated — use max_search_depth",
    } in issues


def test_deprecation_warning_for_config_entry():
    issues = collect_config_issues(
        "defaults: {}\nconfigs:\n  prod:\n    match: {hostname: ['*']}\n    recursive_search: true\n"
    )
    assert any(
        i["severity"] == "warning" and i["message"].startswith("configs.prod:") for i in issues
    )


def test_no_deprecation_warning_when_absent():
    assert all(i["severity"] != "warning" for i in collect_config_issues("defaults: {}\n"))


# test_loader.py — caplog
def test_load_warns_but_parses_recursive_search(tmp_path, caplog):
    # .profiles with defaults.recursive_search: true
    cfg = load_config(path)
    assert cfg.recursive_search is True  # parse tolerance: value still read
    assert any("deprecated" in r.message for r in caplog.records)


# test_template.py
def test_template_has_no_recursive_search():
    assert "recursive_search" not in STARTER_CONFIG_TEMPLATE
```

- [ ] **Step 2: Run to verify they fail**

Run: `uv run pytest tests/core/config/test_diagnostics.py tests/core/config/test_loader.py tests/core/config/test_template.py -v -k "deprecat or recursive_search or warns"`
Expected: FAIL.

- [ ] **Step 3: Implement**

`diagnostics.py` — append before `return issues`:

```python
defaults = raw.get("defaults")
if isinstance(defaults, dict) and "recursive_search" in defaults:
    issues.append(
        {
            "severity": "warning",
            "message": "defaults: recursive_search is deprecated — use max_search_depth",
        }
    )
configs = raw.get("configs")
if isinstance(configs, dict):
    for name, entry in configs.items():
        if isinstance(entry, dict) and "recursive_search" in entry:
            issues.append(
                {
                    "severity": "warning",
                    "message": f"configs.{name}: recursive_search is deprecated — use max_search_depth",
                }
            )
```

`reader.py` — module helper (guard `isinstance(..., dict)` exactly as above; log via the module's logger — add `logger = get_logger(__name__)` using the core telemetry pattern if the module has none), called at the end of `load()` after validation (:157-158) and in `from_content()` after its validation (:88-92). Message: `"recursive_search is deprecated and will be removed; use max_search_depth"` (per-station entries log `configs.<name>.recursive_search ...`).

`template.py` — delete the `# recursive_search:     bool, default false — initial state of the Recursive` + its continuation comment line (~:97-98), the `  recursive_search: false` key (:123), the `#   recursive_search      per-config recursive search override` line (~:353), and the `#   recursive_search: true` example line (~:391). Adjust the neighboring comment lines so alignment stays clean.

- [ ] **Step 4: Run to verify they pass**

Run: `uv run pytest tests/core/config/ -v`
Expected: PASS (whole config suite — the reader/diagnostics/template suites interlock).

- [ ] **Step 5: Commit**

```bash
git add src/profiles/core/config/reader.py src/profiles/core/config/diagnostics.py src/profiles/core/config/template.py tests/core/config/
git commit -m "feat(core): deprecate recursive_search — load/editor warnings, template scrub (#240)"
```

---

### Task 5: Web — depth utils in `scanDefaults.ts`

**Files:**
- Modify: `src/profiles/web/src/utils/scanDefaults.ts` (additive; the file holds only `mergeDirectoryPreference` today)
- Test: `src/profiles/web/src/utils/scanDefaults.test.ts` (extend)

**Interfaces:**
- Produces (used by Task 6): `MIN_UI_SCAN_CAP = 25`, `UNLIMITED_SCAN_DEPTH = 2147483647`, `buildDepthOptions(configDepth: number): number[]` (1..max(floor(configDepth) || 25, 25)), `clampDepth(n: number): number` (floor at 1), `barcodeRecursiveToDepth(val: boolean | undefined, current: number, configDepth: number): number` (`false → 1`, `true → configDepth` — callers pass it pre-clamped, `undefined → current`).

- [ ] **Step 1: Write the failing tests** in `src/profiles/web/src/utils/scanDefaults.test.ts`

```ts
describe("buildDepthOptions", () => {
  it("lists 1..25 when the config depth is the default 10", () => {
    expect(buildDepthOptions(10)).toEqual(Array.from({ length: 25 }, (_, i) => i + 1));
  });
  it("extends to the configured depth — config 40 offers exactly 40", () => {
    const opts = buildDepthOptions(40);
    expect(opts.length).toBe(40);
    expect(opts[39]).toBe(40);
  });
  it("config 0 still yields 1..25 (root-only stays selectable)", () => {
    expect(buildDepthOptions(0)).toEqual(Array.from({ length: 25 }, (_, i) => i + 1));
  });
});
describe("clampDepth", () => {
  it("floors at 1", () => { expect(clampDepth(0)).toBe(1); expect(clampDepth(-5)).toBe(1); });
  it("never clamps above", () => { expect(clampDepth(40)).toBe(40); });
});
describe("barcodeRecursiveToDepth", () => {
  it("false → 1", () => expect(barcodeRecursiveToDepth(false, 5, 10)).toBe(1));
  it("true → config depth", () => expect(barcodeRecursiveToDepth(true, 3, 10)).toBe(10));
  it("undefined → current", () => expect(barcodeRecursiveToDepth(undefined, 3, 10)).toBe(3));
});
```

- [ ] **Step 2: Run to verify they fail**

Run (from `src/profiles/web/`): `npx vitest run src/utils/scanDefaults.test.ts`
Expected: FAIL — exports missing.

- [ ] **Step 3: Implement** in `src/profiles/web/src/utils/scanDefaults.ts` with doc comments stating the ruled semantics (depth 1 = root only; N = N levels below root; config value never clamped above; callers pass `configDepth` pre-`clampDepth`).

- [ ] **Step 4: Run to verify they pass**

Run: `npx vitest run src/utils/scanDefaults.test.ts`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add src/profiles/web/src/utils/scanDefaults.ts src/profiles/web/src/utils/scanDefaults.test.ts
git commit -m "feat(web): depth option-list/clamp/barcode helpers in scanDefaults (#240)"
```

---

### Task 6: Web — SearchBar select + App/hooks/client/types wiring

**Files:**
- Modify: `src/profiles/web/src/api/types.ts` (:16 `recursive_search` → `max_search_depth: number`)
- Modify: `src/profiles/web/src/api/client.ts` (`executeScan` :349-367 params)
- Modify: `src/profiles/web/src/components/SearchBar.tsx` (props :65-110, checkbox block :171-181)
- Modify: `src/profiles/web/src/App.tsx` (every recursive site: :72, :170, :213, :308, :325, :357, :367, :421, :440, :454, :508, :521, :582-585, :600, :616-623, :784, :792, :1022, :1078, :1108-1109, :1139, `useBarcodeMode` deps call)
- Modify: `src/profiles/web/src/hooks/useBarcodeMode.ts` (:75-105 handler + deps interface)
- Test: `src/profiles/web/src/components/SearchBar.test.tsx`, `src/profiles/web/src/api/client.test.ts`, `src/profiles/web/src/hooks/useBarcodeMode.test.tsx`, `src/profiles/web/src/hooks/useDragDropConfig.test.tsx` (update; `useAppCommands.test.tsx` unchanged — its deps stay boolean)

**Interfaces:**
- Consumes: Task 5's exports; server payload from Task 3 (`max_search_depth` replaces `recursive_search`).
- Produces: `executeScan(params: {directory?: string; extension: string; filter_text: string; max_depth: number})` (`ScanParams` derives from it via `Parameters<typeof executeScan>[0]`); `SearchBarProps` gains `depth: number; onDepthChange: (depth: number) => void; configDepth: number` (loses `recursive`/`onRecursiveChange`); `BarcodeModeDeps` gains `configDepth: number`; App state `depth: number` (initial 10) + `configDepth: number` (initial 10).

- [ ] **Step 1: Update the failing tests first** — rewrite `SearchBar.test.tsx` (select renders `buildDepthOptions(configDepth)` options + `∞ (unlimited)`; `onDepthChange` fires with the picked number; `depth === UNLIMITED_SCAN_DEPTH` renders the ∞ option as selected; no checkbox remains), fix `client.test.ts` (fixture `recursive_search: true` → `max_search_depth: 10`; executeScan body assertion `max_depth`), `useBarcodeMode.test.tsx` (`ScanParams` literals `recursive: false` → `max_depth: 10`; deps gain `configDepth`; add mapping cases: barcode `recursive=false` scans with 1, `true` with configDepth, absent keeps current), `useDragDropConfig.test.tsx` (:35 fixture `recursive_search: false` → `max_search_depth: 10`).

- [ ] **Step 2: Run to verify they fail**

Run: `npx vitest run src/components/SearchBar.test.tsx src/api/client.test.ts src/hooks/useBarcodeMode.test.tsx src/hooks/useDragDropConfig.test.tsx`
Expected: FAIL (missing props/exports/type errors).

- [ ] **Step 3: Implement**

`types.ts`: swap the field. `client.ts`: swap the `executeScan` param (`recursive: boolean` → `max_depth: number`); `setWatchMode` untouched.

`SearchBar.tsx`: replace the checkbox block (:171-181) with a `<select>` labeled **Depth** — options from `buildDepthOptions(configDepth)`, then `<option value="unlimited">∞ (unlimited)</option>`; `value={depth === UNLIMITED_SCAN_DEPTH ? "unlimited" : String(depth)}`; `onChange` maps `"unlimited"` → `UNLIMITED_SCAN_DEPTH`, else `Number(...)`; wrap in the existing `Tooltip` pattern (text: "Scan depth — 1: selected directory only; N: up to N levels; ∞: unlimited"); styling matches the neighboring controls (border-line / bg-elevated, shrink-0). Labels stay hardcoded English.

`App.tsx` — every site, mechanically:
- :72 → `const [depth, setDepth] = useState<number>(10);` + `const [configDepth, setConfigDepth] = useState<number>(10);`
- :170 `getScanParams` → `({ directory: activeDirectory, extension: activeExtension, filter_text: filterText, max_depth: depth })`
- :213 barcode apply → `if (values.recursive !== undefined) setDepth(barcodeRecursiveToDepth(values.recursive, depth, configDepth));`
- :308, :357, :440 sync sites → `const d = clampDepth(cfg.max_search_depth); setConfigDepth(d); setDepth(d);`
- :325, :367, :454 post-load scans → pass `max_depth: d` (the local from the sync line above)
- :421, :508, :521, :600, :784, :792 scanWith params → `recursive` → `max_depth: depth`
- :582-585 → `const handleDepthChange = (next: number) => { setDepth(next); scan.scheduleDeferredRescan(); };`
- :616-623 `handleDisableRecursive` → `setDepth(1);` + scanWith `max_depth: 1` (label in FileListTable stays "Turn off recursive")
- :1022, :1078 deps objects → `recursive: depth > 1` (useAppCommands/useGlobalShortcuts untouched)
- :1108-1109 → `depth={depth} onDepthChange={handleDepthChange} configDepth={configDepth}`
- :1139 FileListTable → `recursive={depth > 1}`
- `useBarcodeMode({...})` call → add `configDepth`
Import `barcodeRecursiveToDepth, clampDepth` from `./utils/scanDefaults`.

`useBarcodeMode.ts`: deps interface gains `configDepth: number`; handler (:85-95) → `const nextDepth = barcodeRecursiveToDepth(vals.recursive, params.max_depth, deps.configDepth);` and scanWith passes `max_depth: nextDepth`.

- [ ] **Step 4: Run the whole web suite + typecheck**

Run: `npx vitest run` then `npm run build`
Expected: all green; tsc clean (this also proves no `recursive` reference survived in App).

- [ ] **Step 5: Commit**

```bash
git add src/profiles/web/src
git commit -m "feat(web): Depth select replaces Recursive checkbox; session-only depth wiring (#240)"
```

---

### Task 7: Docs, housekeeping, dist, full gates

**Files:**
- Modify: `docs/configuration-profile.en.md` (:68 defaults-table row, :146 per-station row, :92 and :409 examples, FAQ :674+)
- Modify: `docs/configuration-profile.fr.md` (mirror rows)
- Rebuild: `src/profiles/web/dist/` (committed per repo practice, cf. 2aad198)

**Interfaces:** none (docs + gates).

- [ ] **Step 1: Update the EN doc** — both tables mark the row **Deprecated**: "`recursive_search` — **Deprecated.** Formerly the Recursive checkbox initial state / per-station recursion override; superseded by `max_search_depth`, which now drives the UI Depth dropdown. Still parsed (scanner fallback honored); the web UI ignores it; a deprecation warning is logged." Examples (:92, :409): replace the `recursive_search:` line with a comment noting the deprecation. Sweep: `grep -rin "recursive" docs/` — fix any other "Recursive checkbox" UI references; keep config-level recursion advice (FAQ) that stays true.

- [ ] **Step 2: Mirror the FR doc** (`docs/configuration-profile.fr.md` — same rows/examples, French text).

- [ ] **Step 3: Verify the sync rules** — `git status` for tree changes: no new modules/test files were added (scanDefaults.ts and all test files pre-existed), so `AGENTS.md` and `tests/AGENTS.md` need NO edits; confirm the tree listing still matches reality.

- [ ] **Step 4: Rebuild dist**

Run: `cd src/profiles/web && npm run build`
Expected: `dist/` refreshed (service-worker precache hash bumps).

- [ ] **Step 5: Run the full gates**

```bash
uv run ruff format . && uv run ruff check .
uv run pylint src/profiles --fail-under=8.0
uv run pyright src/profiles
uv run pytest --cov=src/profiles --cov-fail-under=85
cd src/profiles/web && npx vitest run
```

Expected: all green. Fix what they surface (formatting, coverage on the new branches) before committing.

- [ ] **Step 6: Commit**

```bash
git add docs/ src/profiles/web/dist
git commit -m "docs: deprecate recursive_search in config docs; rebuild dist (#240)"
```

---

## Notes for the executor

- Branch: `feat/240-depth-dropdown` off `main` (worktree per `superpowers:using-git-worktrees` at execution time).
- Task order is load-bearing: 1 → 2/3/4 → 5 → 6 → 7. Task 6 consumes the Task 3 payload shape; Tasks 2-4 depend on Task 1's kwarg.
- The issue body's "URL param" touchpoint is wrong (no URL persistence exists; barcode values come from the barcode payload) — the PR description should carry the correction and the two post-check amendments, linking the spec.
- Real-browser smoke (optional but cheap): `uv run profiles --server-only`, pick depths 1/3/∞ in the UI, confirm scan counts on a nested fixture directory (watch the SW-precache gotcha: hard-reload after dist rebuild).
