# Multi-Folder Machine-Config Scan Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Selecting a per-machine config (with >1 `scan:` folders) in the Directory field scans all its folders in one merged, deduplicated pass; watch mode watches every root.

**Architecture:** The core scan pipeline already accepts `Sequence[str]` and dedups across roots — no scanner change. The orphaned Tkinter-era `DirectoryEntry`/`get_directory_combobox_values` core API is repurposed as the web payload. The server's active selection widens from a single `Path` to "config name or path" (`active_config_name` + primary-path accessor), the scan route resolves the selection to a root list, and the single watcher becomes a list of per-root watchers composed at the server layer (above whatever `DirectoryWatcher` is, so #223's redesign composes unchanged).

**Tech Stack:** Python 3 / FastAPI / pydantic (server), React + TypeScript + vitest (web), pytest (Python tests).

**Spec:** `docs/superpowers/specs/2026-11-29-multi-folder-config-scan-design.md` (approved 2026-11-29; its "Reviewer Calls" section is binding). Issue: #255.

## Global Constraints

- Layering (AGENTS.md): all selection/scan logic in `profiles.core.config.service`; server routes delegate; UI stays dumb.
- No new dependencies (Python or npm).
- **Single-folder selections behave byte-identically to today** — same status codes, same warning strings, same response shapes. The only exceptions are additive fields (`directory_entries`, `active_directory_path`, optional `warning` on watch-enable for groups).
- Group entry in the combobox appears **only when a config has more than one non-empty `scan` path**; label = the config name (always present: the YAML key, `reader.py:242`).
- Missing roots never fail silently: they are named in warnings (scan/enable) or `watch_error`.
- Exact strings: single missing dir scan warning stays exactly `"Directory does not exist"`; group scan/enable missing warning: `"{k} of {n} folders do not exist: {p1}, {p2}"`; group scan with zero existing roots → HTTP 400 `f"None of the {n} folders exists: {p1}, {p2}"`; zero-existing watch-enable → `watching: false` + `watch_error` with that same string, **no** HTTP error.
- Quality gates before the final commit: `uv run ruff format --check .`, `uv run ruff check .`, `uv run pylint src/profiles --fail-under=8.0`, `uv run pytest --cov=src/profiles --cov-fail-under=85`, `uv run pyright src/profiles`, and in `src/profiles/web`: `npm run test`.
- Conventional commits (`feat(core): …`, `feat(server): …`, `feat(web): …`, `docs: …`).
- No new Python modules → `AGENTS.md` tree unchanged; do not touch it.

## Review Focus

Failure modes the spec implies that tests must pin (each is pinned in its owning task below):

1. A config name typed in a different case (`PRODUCTION`) still resolves to the group — name matching is case-insensitive. (Task 5)
2. Overlapping roots scanned together show each file once — cross-root dedup by resolved absolute path. (Task 6, extending `tests/core/processing/test_scanner_dedupe.py`)
3. A stale service-worker-cached dist (old bundle) against the new server keeps working — `directories` and every existing response field stay; new fields are additive. (Task 4)
4. A group whose folders are all missing/dead: scan → 400 naming every folder; watch-enable → `watching: false` + message naming every folder. (Tasks 6–7)
5. One root dying mid-watch: the toggle stays on, the other roots keep watching, the user sees exactly one toast for the distinct message. (Tasks 7–8)

---

### Task 1: Core — combobox group entries only for multi-folder configs

**Files:**
- Modify: `src/profiles/core/config/service.py` (`get_directory_combobox_values`, lines 231-301)
- Test: `tests/core/config/test_service.py`

**Interfaces:**
- Consumes: existing `DirectoryEntry(label: str, icon: str, paths: list[str])` (service.py:22-35) — keep the dataclass as is.
- Produces: `get_directory_combobox_values(config: AppConfig) -> list[DirectoryEntry]` with the new gating: a config group entry (`icon="📁"`, `label=cfg.name`, `paths=all non-empty scan paths`) is emitted **only when it has more than one non-empty scan path**; single-folder configs contribute only their 📄 path entry (step 3 of the existing function already emits it).

- [ ] **Step 1: Write the failing tests** in `tests/core/config/test_service.py`

```python
def test_combobox_multi_folder_config_gets_group_and_path_entries():
    """A 2-folder config yields a 📁 group entry plus individual 📄 entries."""
    cfg = _config_with_configs({"station": MachineConfiguration(name="station", scan=("/a", "/b"))})
    entries = get_directory_combobox_values(cfg)
    group = [e for e in entries if e.label == "station"]
    assert len(group) == 1 and group[0].icon == "📁"
    assert group[0].paths == ["/a", "/b"]
    assert sum(1 for e in entries if e.paths == ["/a"]) == 1  # 📄 entry still there


def test_combobox_single_folder_config_gets_no_group_entry():
    """A 1-folder config contributes only its 📄 path entry — no duplicate group."""
    cfg = _config_with_configs({"solo": MachineConfiguration(name="solo", scan=("/only",))})
    entries = get_directory_combobox_values(cfg)
    assert all(not (e.label == "solo" and e.icon == "📁") for e in entries)
    assert [e.paths for e in entries] == [["/only"]]
```

(Reuse the file's existing helpers for building an `AppConfig` with `configurations`; if none exists, add a small `_config_with_configs` factory.)

- [ ] **Step 2: Run to verify failure**

Run: `uv run pytest tests/core/config/test_service.py -k "combobox" -v`
Expected: the multi-folder test FAILS only on the "single folder gets no group entry" assertion pair ordering (current code emits a group for every config); the single-folder test FAILS on the group-entry assertion.

- [ ] **Step 3: Implement the gate** in `get_directory_combobox_values`

In the step-2 loop (service.py:268-286), after `paths = [p for p in cfg.scan if p]`, add `if len(paths) <= 1: continue`. Update the docstring (group entries are for multi-folder configs only). Leave steps 1 and 3 untouched.

- [ ] **Step 4: Run the full service test module**

Run: `uv run pytest tests/core/config/test_service.py -v`
Expected: PASS — fix any pre-existing tests that asserted a group entry for single-folder configs by updating their expectation to the new rule (that IS the intended behavior change; every other assertion must hold unchanged).

- [ ] **Step 5: Commit**

```bash
git add src/profiles/core/config/service.py tests/core/config/test_service.py
git commit -m "feat(core): combobox group entries only for multi-folder configs (#255)"
```

---

### Task 2: Core — startup selection lands on the group

**Files:**
- Modify: `src/profiles/core/config/service.py` (`auto_select_directory`, lines 150-172)
- Test: `tests/core/config/test_service.py`

**Interfaces:**
- Consumes: `select_active_configuration(config, hostname, "", "")` (unchanged).
- Produces: `auto_select_directory(config: AppConfig, hostname: str) -> str` — priority 1 becomes: hostname-matched config with **>1 non-empty scan paths → return `cfg.name`** (the group); matched config with exactly 1 scan path → return that path; then the existing fallbacks (first config with scan, `config.search_dir`). This string is the *committed selection value* Task 4 resolves.

- [ ] **Step 1: Write the failing tests**

```python
def test_auto_select_returns_group_name_for_multi_folder_match():
    cfg = _config_with_configs({"prod": MachineConfiguration(name="prod", scan=("/a", "/b"))})
    assert auto_select_directory(cfg, "any-host") == "prod"


def test_auto_select_returns_path_for_single_folder_match():
    cfg = _config_with_configs({"solo": MachineConfiguration(name="solo", scan=("/only",))})
    assert auto_select_directory(cfg, "any-host") == "/only"
```

- [ ] **Step 2: Run to verify failure**

Run: `uv run pytest tests/core/config/test_service.py -k "auto_select" -v`
Expected: the multi-folder test PASSES (current code already returns the name) — the single-folder test FAILS (current code returns `"solo"`, the name, instead of `"/only"`).

- [ ] **Step 3: Implement** in `auto_select_directory`

Replace the `if active_cfg.scan:` branch with: compute `paths = [p for p in active_cfg.scan if p]`; `return active_cfg.name if len(paths) > 1 else (paths[0] if paths else (active_cfg.name or ""))`. Mirror the same rule in the fallback loop (`for cfg in config.configurations:` → same expression). Update the docstring.

- [ ] **Step 4: Run the module**

Run: `uv run pytest tests/core/config/test_service.py -v`
Expected: PASS (update any pre-existing test asserting the old name-for-single-folder behavior).

- [ ] **Step 5: Commit**

```bash
git add src/profiles/core/config/service.py tests/core/config/test_service.py
git commit -m "feat(core): startup selection lands on the config group (#255)"
```

---

### Task 3: Core — `resolve_selection` (config name or path → roots)

**Files:**
- Modify: `src/profiles/core/config/service.py` (new public API + `__all__`)
- Test: `tests/core/config/test_service.py`

**Interfaces:**
- Consumes: `find_config_by_name` (service.py:75-89, case-insensitive), `Path.expanduser`.
- Produces (the API every later task calls):

```python
@dataclass(frozen=True)
class SelectionResolution:
    """Resolution of a committed Directory-field value (#255).

    value: the committed string (config name or path), as typed/selected.
    roots: every scan root the selection covers (may include non-existent paths).
    primary: first EXISTING root (filesystem consumers use this); None when none exists.
    config_name: the config's name when this is a group selection, else None.
    """

    value: str
    roots: tuple[str, ...]
    primary: str | None
    config_name: str | None


def resolve_selection(config: AppConfig, value: str) -> SelectionResolution | None:
    """Resolve a directory-field value to scan roots.

    Name match (case-insensitive) with >1 non-empty scan paths → group
    (roots = all of them). Name match with exactly 1 → that path (config_name
    None — it behaves as a plain folder). Name match with 0 scan paths → None
    (caller falls through to path handling). No name match → single path
    (primary = the path when it is an existing dir, else None). Empty value →
    None. Never raises.
    """
```

Add both names to `__all__`.

- [ ] **Step 1: Write the failing tests**

```python
def test_resolve_selection_group():
    cfg = _config_with_configs({"prod": MachineConfiguration(name="prod", scan=("/a", "/b"))})
    r = resolve_selection(cfg, "prod")
    assert (r.value, r.roots, r.config_name) == ("prod", ("/a", "/b"), "prod")
    assert r.primary in ("/a", "/b") or r.primary is None  # depends on disk; see note


def test_resolve_selection_is_case_insensitive():
    cfg = _config_with_configs({"prod": MachineConfiguration(name="prod", scan=("/a", "/b"))})
    assert resolve_selection(cfg, "PROD") is not None
    assert resolve_selection(cfg, "PROD").config_name == "prod"


def test_resolve_selection_single_folder_name_resolves_to_path():
    cfg = _config_with_configs({"solo": MachineConfiguration(name="solo", scan=("/only",))})
    r = resolve_selection(cfg, "solo")
    assert r.roots == ("/only",) and r.config_name is None


def test_resolve_selection_unknown_name_is_treated_as_path(tmp_path):
    r = resolve_selection(_config_with_configs({}), str(tmp_path))
    assert r.roots == (str(tmp_path),) and r.primary == str(tmp_path) and r.config_name is None


def test_resolve_selection_missing_path_primary_is_none():
    r = resolve_selection(_config_with_configs({}), "/definitely/missing/dir")
    assert r.roots == ("/definitely/missing/dir",) and r.primary is None


def test_resolve_selection_empty_is_none():
    assert resolve_selection(_config_with_configs({}), "") is None
```

For the group test's disk-dependent `primary`, use `tmp_path`-based scan paths so the assertion is exact: build the config with `scan=(str(tmp_path / "a"), str(tmp_path / "b"))`, create only `a`, assert `r.primary == str(tmp_path / "a")`.

- [ ] **Step 2: Run to verify failure**

Run: `uv run pytest tests/core/config/test_service.py -k "resolve_selection" -v`
Expected: FAIL — `ImportError: cannot import name 'resolve_selection'`.

- [ ] **Step 3: Implement** `SelectionResolution` + `resolve_selection` per the docstring above. Name matching delegates to `find_config_by_name`; path resolution uses `Path(value).expanduser()` and `is_dir()` for `primary`. Keep the function pure (no normalize_user_path — callers normalize first).

- [ ] **Step 4: Run the module**

Run: `uv run pytest tests/core/config/test_service.py -v`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add src/profiles/core/config/service.py tests/core/config/test_service.py
git commit -m "feat(core): resolve_selection unifies config-name and path selections (#255)"
```

---

### Task 4: Server — selection state, config response, startup-on-group

**Files:**
- Modify: `src/profiles/server/state.py` (ServerState)
- Modify: `src/profiles/server/routes/config.py` (`_config_response` lines 93-149)
- Test: `tests/server/routes/test_config.py`

**Interfaces:**
- Consumes: `auto_select_directory`, `resolve_selection`, `get_directory_combobox_values` (Tasks 1-3), imported as `config_service`.
- Produces (later tasks rely on all four):
  - `ServerState.active_config_name: str | None = None` — set iff the selection is a config group.
  - `ServerState.primary_active_directory() -> Path | None` — `active_config_name` set → first **existing** scan root of that config in `state.config` (fall through configs' scan lists in order); else `active_directory`.
  - `_config_response` additions: `"directory_entries": [{"label": str, "icon": str, "paths": [str]}]` (from `get_directory_combobox_values`), `"active_directory"` echoes the **committed selection** (the config name when `active_config_name` is set, else `str(active_directory)`), `"active_directory_path": str(primary_active_directory() or "")`. All existing keys, including `directories`, stay byte-identical in shape.
  - Startup block (lines 104-115) replaced: when `state.active_directory` is unset AND `active_config_name` is None → `selected = auto_select_directory(cfg, hostname)`; `resolution = resolve_selection(cfg, selected)`; group resolution → `active_config_name = resolution.config_name`, `active_directory = Path(resolution.primary)` when primary exists else fall through; else `active_directory = Path(resolution.primary)` when primary exists; fall-through (`available_dirs[0]`, then `default_search_directory()`) clears `active_config_name` to `None` and applies exactly as today.
  - Path consumers switch to the accessor (Reviewer Call 1): `POST /api/config/create` (config.py:312) writes `search_dir=state.primary_active_directory() or default_search_directory()`; `POST /api/config/template` (config.py:339) renders `{cwd}` from `default_search_directory(state.primary_active_directory())`. A group name can never land in a starter config or a rendered template.

- [ ] **Step 1: Write the failing tests** in `tests/server/routes/test_config.py` (reuse the file's existing client/state fixtures)

```python
def test_config_response_group_startup(tmp_path, ...):
    """A multi-folder hostname-matched config starts on the group entry."""
    # build a .profiles with configs: prod: match.hostname ["*"], scan [dir_a, dir_b]
    # (dir_a exists on disk, dir_b does not), load it into ServerState
    # with active_directory=None, call _config_response(state)
    body = ...
    assert body["active_directory"] == "prod"
    assert body["active_directory_path"] == str(dir_a)
    entries = {e["label"]: e for e in body["directory_entries"]}
    assert entries["prod"]["icon"] == "📁" and entries["prod"]["paths"] == [str(dir_a), str(dir_b)]
    assert "directories" in body  # back-compat key survives

def test_config_response_single_folder_startup_unchanged(...):
    """A single-folder config starts on its path; echo stays the path."""
    body = ...
    assert body["active_directory"] == str(dir_a)
    assert body["active_directory_path"] == str(dir_a)
```

- [ ] **Step 2: Run to verify failure**

Run: `uv run pytest tests/server/routes/test_config.py -k "startup" -v`
Expected: FAIL — `active_directory` echoes a path today (no name echo), and `directory_entries`/`active_directory_path` keys are absent.

- [ ] **Step 3: Implement** — add the state field + accessor, then rewrite the startup block and extend the response dict per Interfaces. The echo rule: `"active_directory": state.active_config_name or (str(state.active_directory) if state.active_directory else "")`. Keep the `if not available_dirs:` fallback (line 117-118) as is.

- [ ] **Step 4: Run the module**

Run: `uv run pytest tests/server/routes/test_config.py -v`
Expected: PASS — existing tests must hold unchanged (they pin the single-folder shapes). Add one test beside the startup pair:

```python
def test_create_with_group_selected_writes_primary_path(...):
    """POST /api/config/create with a group active writes a real search_dir."""
    # select group "prod" (2 roots, first exists) → POST /create {"directory": tmp_path}
    # read the written .profiles → search_dir == str(primary root), never "prod"
```

- [ ] **Step 5: Commit**

```bash
git add src/profiles/server/state.py src/profiles/server/routes/config.py tests/server/routes/test_config.py
git commit -m "feat(server): selection state with group echo, primary path, directory_entries (#255)"
```

---

### Task 5: Server — select-directory accepts config names

**Files:**
- Modify: `src/profiles/server/routes/config.py` (`select_directory`, lines 573-581)
- Test: `tests/server/routes/test_config.py`

**Interfaces:**
- Consumes: `resolve_selection` (Task 3), `normalize_user_path` (existing import), Task 4's state fields.
- Produces: `POST /api/config/select-directory` resolution order: ① `normalized = normalize_user_path(payload.directory)`; ② `resolution = resolve_selection(state.config, normalized)`; ③ group (`resolution.config_name` set) → `active_config_name = resolution.config_name`, `active_directory = Path(resolution.primary)` — 400 `"Directory does not exist"` when `primary is None`; ④ no resolution or non-group → clear `active_config_name = None`, then the existing `exists/is_dir` 400 guard + `active_directory = path` exactly as today. Response: `_config_response(state)` (Task 4's echo makes the name round-trip).

- [ ] **Step 1: Write the failing tests**

```python
def test_select_directory_by_group_name(...):
    """Posting the config name selects the group: echo = name, path = primary."""
    resp = await select via client, json={"directory": "prod"}   # 2-folder config in state.config
    assert resp.status_code == 200
    body = resp.json()
    assert body["active_directory"] == "prod"
    assert state.active_directory == Path(primary_root)

def test_select_directory_group_name_case_insensitive(...):
    assert client.post(..., json={"directory": "PROD"}).status_code == 200  # Review Focus 1

def test_select_directory_single_folder_name_lands_on_path(...):
    body = client.post(..., json={"directory": "solo"}).json()
    assert body["active_directory"] == str(only_root)

def test_select_directory_unknown_name_still_400s(...):
    assert client.post(..., json={"directory": "nope"}).status_code == 400

def test_select_directory_group_with_no_existing_root_400s(...):
    # config with 2 scan paths, neither exists
    assert client.post(..., json={"directory": "ghost"}).status_code == 400
```

- [ ] **Step 2: Run to verify failure**

Run: `uv run pytest tests/server/routes/test_config.py -k "select_directory" -v`
Expected: the group/single-folder-name tests FAIL with 400 (names are rejected today); the unknown-name and plain-path tests PASS (unchanged behavior).

- [ ] **Step 3: Implement** the ①-④ resolution in `select_directory`.

- [ ] **Step 4: Run the module**

Run: `uv run pytest tests/server/routes/test_config.py -v`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add src/profiles/server/routes/config.py tests/server/routes/test_config.py
git commit -m "feat(server): select-directory resolves config names to groups (#255)"
```

---

### Task 6: Server — multi-root scan + status label

**Files:**
- Modify: `src/profiles/server/routes/scan.py` (`execute_scan` lines 57-179, `scan_status_payload` lines 520-532)
- Extend: `tests/core/processing/test_scanner_dedupe.py` (pin per-root display paths)
- Test: `tests/server/routes/test_scan.py`

**Interfaces:**
- Consumes: `resolve_selection` (Task 3), `scanner.scan_and_process_dynamic(directories: Sequence[str], …)` (existing multi-root support).
- Produces:
  - In `execute_scan`, after the `payload.directory` block (line 77-78): resolve the selection — `normalized = normalize_user_path(payload.directory)` when sent, else the current selection value (`state.active_config_name or str(state.active_directory) or ""`); `resolution = resolve_selection(state.config, normalized)`; on group → `state.active_config_name = resolution.config_name`, `state.active_directory = Path(resolution.primary)` when primary exists else `Path(resolution.value)`; on plain path / None resolution → clear `active_config_name` and set `active_directory` as today. Then `roots = [Path(p) for p in resolution.roots]` (fall back to `[state.active_directory]` when resolution is None); `existing_roots` / `missing` partitioned by `.exists()`.
  - Zero-existing group (`len(roots) > 1 and not existing_roots`) → `raise HTTPException(400, f"None of the {len(roots)} folders exists: {', '.join(missing)}")` — AFTER the watch-retarget block so a running watch still stops (reuse the existing stop call with `error=` the same string).
  - Single missing root → today's exact early return (count 0, warning `"Directory does not exist"`).
  - Otherwise scan `directories=[str(r) for r in existing_roots]`; response `{"count": …, "directory": <label>}` plus `"warning"` only when `missing` (single → the legacy string; multi → `f"{len(missing)} of {len(roots)} folders do not exist: {', '.join(missing)}"`).
  - `scan_status_payload`'s `"directory"`: when `state.active_config_name` and the named config has n>1 non-empty scan paths → `f"{name} ({n} folders)"`; else today's value.

- [ ] **Step 1: Pin the core pipeline** — extend `tests/core/processing/test_scanner_dedupe.py`:

```python
def test_multi_root_display_paths_stay_relative_to_own_root(tmp_path):
    """Each row's rel_path is relative to ITS OWN root (Review Focus 2 companion)."""
    # root_a/file1.lnk, root_b/file2.lnk → scan_and_process([a, b]) →
    # {f.rel_path for f in results} == {"file1.lnk", "file2.lnk"}
```

Run: `uv run pytest tests/core/processing/test_scanner_dedupe.py -v` — the existing dedup tests must already PASS (they pin Review Focus 2); only the new display-path test may need the implementation check (it should pass as-is; if it fails, the pin found a real bug — stop and investigate, do not "fix" the scanner blindly).

- [ ] **Step 2: Write the failing server tests** in `tests/server/routes/test_scan.py`

```python
def test_scan_group_merges_and_dedups(tmp_path, ...):
    """Group selection scans both roots; a file present in both appears once."""
    # config prod scan [a, b]; a/x.lnk, b/x.lnk, b/y.lnk on disk (x identical rel name)
    # POST /api/scan {"directory": "prod", "extension": "", "filter_text": "", "max_depth": 1}
    body = ...
    assert body["count"] == 2 and body["directory"] == "prod (2 folders)"

def test_scan_group_with_missing_root_warns(...):
    # roots a (exists), ghost (missing) → 200, count == files under a,
    # warning == f"1 of 2 folders do not exist: {ghost}"

def test_scan_single_missing_directory_unchanged(...):
    # single missing path → 200, warning == "Directory does not exist"  (byte-identical)

def test_scan_group_all_missing_400s(...):
    # 2 missing roots → 400, detail names both

def test_scan_payload_directory_name_resolves(...):
    # POST directory "prod" with an empty selection state resolves and scans both roots

def test_scan_single_folder_flows_unchanged(...):
    # existing path-scans behave identically (assert one pre-existing test still passes)
```

- [ ] **Step 3: Run to verify failure**

Run: `uv run pytest tests/server/routes/test_scan.py -k "group or payload_directory" -v`
Expected: group tests FAIL (single-dir scan of the name, or 400); `test_scan_single_missing_directory_unchanged` and the unchanged-flows test PASS.

- [ ] **Step 4: Implement** the resolution + roots partition + response/label changes in `execute_scan` and `scan_status_payload`. Keep the derived-intent (#240) and watch bookkeeping blocks' order: resolution first, watch retarget second (it consumes `existing_roots` — pass `[str(r) for r in existing_roots]`-based comparison; with Task 7 not yet landed, keep the retarget code operating on `state.active_directory` exactly as today — Task 7 rewrites it).

- [ ] **Step 5: Run both suites**

Run: `uv run pytest tests/server/routes/test_scan.py tests/core/processing/test_scanner_dedupe.py -v`
Expected: PASS — pre-existing scan tests unchanged.

- [ ] **Step 6: Commit**

```bash
git add src/profiles/server/routes/scan.py tests/server/routes/test_scan.py tests/core/processing/test_scanner_dedupe.py
git commit -m "feat(server): multi-root scans for config-group selections (#255)"
```

---

### Task 7: Server — per-root watcher set

**Files:**
- Modify: `src/profiles/server/state.py` (`watcher` field → `watchers`)
- Modify: `src/profiles/server/routes/scan.py` (watch helpers lines 194-304, `set_watch_mode` lines 307-332, retarget block in `execute_scan`, `scan_status_payload`)
- Test: `tests/server/routes/test_scan_watch.py`

**Interfaces:**
- Consumes: `DirectoryWatcher(directory, exclude_dirs, max_depth, on_change, on_error)` (unchanged core), Task 6's `existing_roots` computation.
- Produces:
  - `ServerState.watchers: list[DirectoryWatcher]` (replaces `watcher`; all 7 `state.watcher` sites in scan.py updated; watching = `bool(state.watchers)`; `interval_s` = `max((w.interval_s for w in state.watchers), default=None)` — the slowest root, per spec).
  - `_detach_watchers(state) -> list[DirectoryWatcher]` (swap out under `_watch_lock`).
  - `_watcher_error_exit(state, owner, message)` — identity-checked removal of *owner* from `state.watchers` + `watch_error = message`. N>1 → the rest keep running (degrade); N was 1 → list empties → today's un-toggle.
  - `_stop_watchers(state, *, error=None)` — ops lock, detach, set error, stop each (join discipline unchanged).
  - `_start_watchers(state, *, roots: list[Path], recursive, max_depth_override=None)` — ops lock; detach old; clear stale `watch_error`; per root: `effective_search_boundary(str(root), …)` then one `DirectoryWatcher` with a shared `_on_change` (bump `watch_seq`) and per-root `on_error` bound via default-arg capture (`def _on_error(message, *, _box=error_box)`) to avoid the loop-closure bug; store the new list BEFORE stopping the old (no gap).
  - `set_watch_mode` enable: selection value = `state.active_config_name or str(state.active_directory)`; 400 `"Active directory is not set"` when empty (unchanged); `roots` from `resolve_selection(state.config, value)` (fallback `[active_directory]`). **Single root (len ≤ 1): start it even when missing** — shipped enable-then-error byte-for-byte. **Group:** start on `existing_roots` only; when none exist → `_stop_watchers` + `watch_error = f"None of the {len(roots)} folders exists: …"`; when partial → `watch_error = f"{k} of {n} folders do not exist: …"` so SSE names the skipped roots. Response: `{"watching": bool, "interval_s": float | None}` + `"warning"` (same message) only for the group-partial case.
  - `execute_scan` retarget: `same_watch_target = [w.directory for w in state.watchers] == existing_roots and eff_recursive == state.watch_recursive and payload.max_depth == state.watch_max_depth`; on change → `_start_watchers(roots=existing_roots, …)` or `_stop_watchers(error=…)` when `existing_roots` is empty.

- [ ] **Step 1: Write the failing tests** in `tests/server/routes/test_scan_watch.py`

```python
def test_enable_group_starts_one_watcher_per_existing_root(...):
    # 3 roots, 1 missing → len(state.watchers) == 2, response watching True,
    # warning names the missing one

def test_enable_group_zero_existing_no_http_error(...):
    # 2 missing roots → 200, watching False, watch_error names both (Review Focus 4)

def test_enable_single_dead_directory_unchanged(...):
    # 1 missing root → watcher IS started (enable-then-error shipped behavior)

def test_dead_root_degrades_others_keep_watching(...):
    # 2 watchers; fire watcher[0].on_error("share down") →
    # state.watchers == [watcher[1]], watch_error == "share down", watching still True

def test_single_root_death_stops_watch(...):
    # 1 watcher fires on_error → watchers empty, watch_error set (today's behavior)

def test_retarget_on_scan_replaces_set(...):
    # watching group [a, b]; scan directory=path c → state.watchers == [watcher(c)]

def test_interval_s_reports_slowest(...):
    # stub two watcher interval_s values → payload interval == max
```

- [ ] **Step 2: Run to verify failure**

Run: `uv run pytest tests/server/routes/test_scan_watch.py -v`
Expected: FAIL — `state.watchers` doesn't exist (`AttributeError`); pre-existing tests referencing `state.watcher` fail too (they are updated in Step 4).

- [ ] **Step 3: Implement** per Interfaces. Update the 7 `state.watcher` sites in scan.py; update every pre-existing test that read `state.watcher` to `state.watchers[0]` / `len(state.watchers)` — their *assertions about observable behavior* must stay identical (single-root external behavior is pinned by the anti-goal).

- [ ] **Step 4: Run the watch + scan suites**

Run: `uv run pytest tests/server/routes/test_scan_watch.py tests/server/routes/test_scan.py -v`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add src/profiles/server/state.py src/profiles/server/routes/scan.py tests/server/routes/test_scan_watch.py
git commit -m "feat(server): per-root watcher set for multi-folder watch (#255)"
```

---

### Task 8: Web — labeled combobox, path consumers, degraded-root toast

**Files:**
- Modify: `src/profiles/web/src/api/types.ts` (`AppConfigData`, `ScanWatchResponse`)
- Create: `src/profiles/web/src/utils/directoryLabel.ts` + `src/profiles/web/src/utils/directoryLabel.test.ts`
- Modify: `src/profiles/web/src/components/HeaderBar.tsx` (props + pass-through)
- Modify: `src/profiles/web/src/App.tsx` (label wiring, `activeDirectoryPath` consumers)
- Modify: `src/profiles/web/src/hooks/useWatchMode.ts` + `useWatchMode.test.ts`
- Create: `src/profiles/web/src/components/HeaderBar.test.tsx`

**Interfaces:**
- Consumes: `GET /api/config` → `directory_entries`, `active_directory_path` (Task 4); watch-enable/`watch_error` messages (Task 7).
- Produces:
  - types.ts: `export interface DirectoryEntryData { label: string; icon: string; paths: string[]; }`; `AppConfigData.directory_entries?: DirectoryEntryData[]`; `AppConfigData.active_directory_path?: string`; `ScanWatchResponse.warning?: string` (informational — the toast rides the SSE `watch_error`, the client does not act on this field).
  - `makeDirectoryLabel(entries?: DirectoryEntryData[]): (value: string) => string` — identity for non-group values; for a group (`paths.length > 1`) → `` `${icon} ${label} — ${paths.length} folders` ``.
  - HeaderBar: new optional prop `directoryOptionLabel?: (value: string) => string` forwarded to `EditableCombobox`'s existing `optionLabel` (values stay the bare committed strings).
  - App: `activeDirectoryPath` state synced from every config response (`cfg.active_directory_path ?? ""`) in `initializeFromConfig`, `handleDirectoryChange`, `handleDirectoryPicked`, `handleConfigLoaded`; `handleOpenActiveDirectory` and `handleGoToParentDirectory` use `activeDirectoryPath || activeDirectory`; terminal wiring becomes `onOpenTerminal={() => handleOpenDirectoryInTerminal(activeDirectoryPath || activeDirectory)}`.
  - useWatchMode: after the transition block, when `tick.watching && wasWatching && tick.watchError && tick.watchError !== lastErrorRef.current` → record it and `showToast(tick.watchError, "error")` once (degraded-root visibility while other roots keep watching).

- [ ] **Step 1: Write the failing tests**

`directoryLabel.test.ts`:
```ts
it("dresses group entries and leaves paths bare", () => {
  const label = makeDirectoryLabel([
    { label: "prod", icon: "📁", paths: ["/a", "/b", "/c"] },
    { label: "/only", icon: "📄", paths: ["/only"] },
  ]);
  expect(label("prod")).toBe("📁 prod — 3 folders");
  expect(label("/only")).toBe("/only");
  expect(label("/typed/by/hand")).toBe("/typed/by/hand");
  expect(makeDirectoryLabel(undefined)("/x")).toBe("/x");
});
```

`useWatchMode.test.ts` (new case beside the existing error tests):
```ts
it("toasts a distinct watch_error once while still watching", async () => {
  // feed tick {watching: true, watch_error: "share down"} twice + a repeat → exactly one error toast
});
```

`HeaderBar.test.tsx`:
```tsx
it("renders group labels in the directory list while committing bare values", () => {
  // render HeaderBar with directoryOptionLabel; open the list; assert the
  // option shows "📁 prod — 2 folders"; click it; assert onDirectoryChange received "prod"
});
```

- [ ] **Step 2: Run to verify failure**

Run: `cd src/profiles/web && npx vitest run src/utils/directoryLabel.test.ts src/hooks/useWatchMode.test.ts src/components/HeaderBar.test.tsx`
Expected: directoryLabel import fails; the two component tests FAIL (prop/hook behavior absent).

- [ ] **Step 3: Implement** types, util, HeaderBar prop, App wiring (all five sync sites + three consumers + label memo `useMemo(() => makeDirectoryLabel(config?.directory_entries), [config])`), useWatchMode branch.

- [ ] **Step 4: Run the web suite**

Run: `cd src/profiles/web && npm run test`
Expected: PASS — all existing tests unchanged.

- [ ] **Step 5: Commit**

```bash
git add src/profiles/web/src
git commit -m "feat(web): config-group entries, primary-path consumers, degraded-root toast (#255)"
```

---

### Task 9: Docs, dist, full quality gates

**Files:**
- Modify: `docs/configuration-profile.en.md`, `docs/configuration-profile.fr.md`
- Modify: `docs/superpowers/specs/2026-11-26-watch-mode-design.md` (cross-ref note only)
- Rebuild: `src/profiles/web/dist/` (committed — it is what the packaged server serves)

- [ ] **Step 1: Docs.** In both configuration-profile docs, extend the `defaults.search_dir` row's "Directory field" prose (and the Configuration Editor section if it references the field) with: a config whose `scan:` list has more than one folder appears as a group entry `📁 <name> — N folders`; selecting it scans all folders merged and deduplicated; missing folders are named in a warning; watch follows all folders; individual folder entries remain. Add one line to the #223 watch-mode design doc: multi-root watch composition landed via #255; the redesign must preserve it (its retarget policy becomes "replace the watcher set").

- [ ] **Step 2: Rebuild dist**

Run: `cd src/profiles/web && npm run build`
Expected: clean `tsc -b && vite build`.

- [ ] **Step 3: Full gates**

```bash
uv run ruff format --check .
uv run ruff check .
uv run pylint src/profiles --fail-under=8.0
uv run pytest --cov=src/profiles --cov-fail-under=85
uv run pyright src/profiles
cd src/profiles/web && npm run test
```
Expected: all green. Fix what they surface before committing.

- [ ] **Step 4: Commit**

```bash
git add docs src/profiles/web/dist
git commit -m "docs: multi-folder config scan in configuration guides; rebuild dist (#255)"
```
