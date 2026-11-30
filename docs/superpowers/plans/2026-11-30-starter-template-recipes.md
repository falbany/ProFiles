# Starter Template Recipes and `{home}` Placeholder Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Make the generated `.profiles` a truthful, copy-paste-safe teaching document — `{home}`-based recipes for user folders, multi-folder scans, depth caps, a first-place match-less fallback, and corrected merge/path/depth semantics.

**Architecture:** `template.py` gains a `render_starter_template(*, cwd, home)` renderer and a rewritten `CONFIGS` section. `write_starter_config` passes the current user's home and keeps a defaulted `home=` parameter so existing callers are unchanged. The server's `POST /api/config/template` renders through the same function. Docs are corrected in EN/FR; tests pin the rendered recipes, YAML quoting, and selection order.

**Tech Stack:** Python 3.11+, pydantic schema, YAML (`ruamel`/`PyYAML` in tests), FastAPI route tests with httpx, pytest.

**Spec:** `docs/superpowers/specs/2026-11-30-starter-template-recipes-design.md` (approved 2026-11-30). Issue: #259.

## Global Constraints

- `profiles.core` stays UI-free (no imports from `profiles.web`, `profiles.server`, `profiles.desktop`).
- No YAML schema changes and no new config keys — the recipes use existing keys only.
- `downloads`, `dev`, and `production` stay **commented**; `base` (first, no `match`) and `user_folders` are **active**. `base` is the selector's first-config fallback; `user_folders` is an active `📁 user_folders — 3 folders` group, not auto-selected.
- `{home}` is rendered from `Path.home().as_posix()` (forward slashes on every OS); `write_starter_config(home=Path(...))` also normalizes with `.as_posix()`.
- Both placeholders are interpolated **inside single-quoted YAML scalars**, so `'` must be escaped as `''`.
- `~` expansion in `scan:` paths is out of scope (approach C, deferred).
- Regex examples are single-quoted in the generated YAML; the Python source writes `\\d` / `\\.` so the rendered file keeps one backslash.
- Docs EN/FR stay in sync; `docs/configuration-matching-guide.fr.md` (0 bytes) is out of scope.
- **Do not commit:** the user has not requested a commit. Stop after green verification.
- Targeted test runs use `--no-cov` (the project `addopts` enforces an 85% coverage gate that a single module cannot satisfy). The final full-suite run uses coverage.
- Quality gates: `uv run ruff format --check`, `uv run ruff check`, `uv run pylint src/profiles/core --fail-under=9.88`, `uv run pytest`.

## Review Focus

Failure modes the spec implies that tests must pin (each is pinned in the task noted):

1. A home folder containing `'` (`C:/Users/O'Brien`) must produce parseable YAML and round-trip to the original path. (Task 1, `test_home_with_apostrophe_is_yaml_safe`.)
2. Uncommenting a regex recipe must not lose backslashes or raise `unknown escape character 'd'`. (Task 1, `test_production_regexes_keep_single_backslash`.)
3. A machine matching `production` must select it even though `base` is first and `user_folders` is active; an unmatched machine must fall back to the first config, `base`; `user_folders` stays available as a group without being auto-selected. (Task 1, ordering, fallback, and active-group tests.)
4. A Windows home path must appear with forward slashes in recipes, never mixed `C:\.../Downloads`. (Task 1, `test_writes_with_custom_home`.)
5. The editor's **New** draft (server route) must substitute both placeholders and still validate — not just `--init`. (Task 2, `test_template_substitutes_home` and the existing validation test.)

---

### Task 1: Template recipes, `{home}` renderer, and writer

**Files:**
- Modify: `src/profiles/core/config/template.py`
- Modify: `src/profiles/core/actions.py:297-320`
- Test: `tests/core/config/test_template.py`
- Test: `tests/core/test_actions.py:190-239`
- Test: `tests/core/config/test_reader_robustness.py:153-166`

**Interfaces:**
- Consumes: existing `STARTER_CONFIG_TEMPLATE: str`.
- Produces: `render_starter_template(*, cwd: str, home: str) -> str`.
- Produces: `write_starter_config(path: Path, *, cwd: Path | str | None = None, home: Path | str | None = None, logger: logging.Logger | None = None) -> ActionResult`; `home=None` means `Path.home().as_posix()`.
- `propose_config_creation` (`core/config/loader.py`) and `propose_creation` (`launch/creation.py`) keep calling `write_starter_config` without `home`; no edits there.

- [ ] **Step 1: Write the failing renderer and recipe tests** in `tests/core/config/test_template.py`

Hoist `import re`, `import yaml`, and `AppConfigYaml` to module level (and delete the local copies inside `test_commented_examples_validate_against_schema`). Add `render_starter_template` and `select_active_configuration` imports. Add this helper near the top:

```python
def _render(home: str = "/home/tester") -> str:
    """Render the starter with fixed test paths."""
    return render_starter_template(cwd="/tmp", home=home)


def _uncommented_configs() -> str:
    """Return the generated ``configs:`` block with one ``# `` removed."""
    body = _render()
    start = body.index("configs:")
    end = body.index("# =====", start)
    return re.sub(r"(?m)^(\s*)# ", r"\1", body[start:end])
```

Replace every `STARTER_CONFIG_TEMPLATE.format(cwd="/tmp")` / `.format(cwd="/my/dir")` in the file with `_render()` / `render_starter_template(...)`. Add to `TestStarterTemplate`:

```python
def test_has_home_placeholder(self) -> None:
    assert "{home}" in STARTER_CONFIG_TEMPLATE


def test_formats_home(self) -> None:
    body = _render(home="/my/home")
    assert "/my/home/Downloads" in body


def test_escapes_apostrophes_in_placeholders(self) -> None:
    body = render_starter_template(cwd="/work/O'Brien", home="/home/O'Brien")
    assert "O''Brien" in body


def test_rendered_template_has_no_unresolved_placeholders(self) -> None:
    body = _render()
    assert "{cwd}" not in body
    assert "{home}" not in body
```

Add a new class:

```python
class TestStarterTemplateRecipes:
    def test_recipes_uncomment_to_valid_schema(self) -> None:
        doc = yaml.safe_load(_uncommented_configs())
        schema = AppConfigYaml.model_validate(doc)
        assert list(schema.configs) == ["base", "downloads", "user_folders", "dev", "production"]
        assert schema.configs["base"].match.hostname == []
        assert schema.configs["user_folders"].max_search_depth == 2
        assert schema.configs["production"].scan == [
            "Z:/Projects/Engineering",
            "Z:/Projects/Shared",
        ]

    def test_production_regexes_keep_single_backslash(self) -> None:
        schema = AppConfigYaml.model_validate(yaml.safe_load(_uncommented_configs()))
        assert schema.configs["production"].match.hostname == [
            "COMPUTER-1",
            r"re:^WS-\d+$",
        ]
        assert schema.configs["production"].match.ip == [
            "172.16.40.*",
            r"re:^10\.0\.\d+\.\d+$",
        ]

    def test_production_wins_over_base_for_its_hostname(self) -> None:
        config = ConfigReader.from_content(_uncommented_configs())
        selected = select_active_configuration(config, "COMPUTER-1", "", "")
        assert selected is not None
        assert selected.name == "production"

    def test_user_folders_is_active_by_default(self) -> None:
        config = ConfigReader.from_content(_render())
        assert [c.name for c in config.configurations] == ["base", "user_folders"]
        assert config.configurations[1].scan == (
            "/home/tester/Downloads",
            "/home/tester/Desktop",
            "/home/tester/Documents",
        )

    def test_unmatched_machine_falls_back_to_base(self) -> None:
        config = ConfigReader.from_content(_uncommented_configs())
        selected = select_active_configuration(config, "OTHER-MACHINE", "", "")
        assert selected is not None
        assert selected.name == "base"
```

- [ ] **Step 2: Run to verify failure**

Run: `uv run pytest tests/core/config/test_template.py -q --no-cov`
Expected: FAIL — `ImportError: cannot import name 'render_starter_template'` and `{home}` assertions fail.

- [ ] **Step 3: Write the failing writer tests** in `tests/core/test_actions.py`, inside `TestWriteStarterConfig`

```python
def test_defaults_home_to_path_home(self, tmp_path: Path) -> None:
    """With no home argument, Path.home() is embedded."""
    target = tmp_path / ".profiles"
    result = write_starter_config(target)

    assert result.status is ActionStatus.SUCCESS
    body = target.read_text(encoding="utf-8")
    assert Path.home().as_posix().replace("'", "''") in body


def test_writes_with_custom_home(self, tmp_path: Path) -> None:
    """A custom home is embedded with forward slashes."""
    target = tmp_path / ".profiles"
    result = write_starter_config(target, home=Path("C:/Users/tester"))

    assert result.status is ActionStatus.SUCCESS
    body = target.read_text(encoding="utf-8")
    assert "C:/Users/tester/Downloads" in body


def test_home_with_apostrophe_is_yaml_safe(self, tmp_path: Path) -> None:
    """A home containing an apostrophe is escaped and the recipe parses."""
    import re

    import yaml

    target = tmp_path / ".profiles"
    result = write_starter_config(target, home=Path("C:/Users/O'Brien"))

    assert result.status is ActionStatus.SUCCESS
    body = target.read_text(encoding="utf-8")
    assert "O''Brien/Downloads" in body
    start = body.index("configs:")
    end = body.index("# =====", start)
    doc = yaml.safe_load(re.sub(r"(?m)^(\s*)# ", r"\1", body[start:end]))
    assert doc["configs"]["downloads"]["scan"] == ["C:/Users/O'Brien/Downloads"]
```

- [ ] **Step 4: Run to verify failure**

Run: `uv run pytest tests/core/test_actions.py::TestWriteStarterConfig -q --no-cov`
Expected: FAIL — `TypeError: write_starter_config() got an unexpected keyword argument 'home'`.

- [ ] **Step 5: Add `{home}` quoting assertions** in `test_cross_platform_path_handling` (`tests/core/config/test_reader_robustness.py`)

```python
    assert "scan: '{home}/Downloads'" in STARTER_CONFIG_TEMPLATE
    assert 'scan: "{home}/Downloads"' not in STARTER_CONFIG_TEMPLATE
```

- [ ] **Step 6: Run to verify failure**

Run: `uv run pytest tests/core/config/test_reader_robustness.py::test_cross_platform_path_handling -q --no-cov`
Expected: FAIL — the `{home}` line is absent from the template.

- [ ] **Step 7: Implement the template and renderer** in `src/profiles/core/config/template.py`

Replace the module docstring's escaping paragraph with:

```text
Escaping rules inside ``STARTER_CONFIG_TEMPLATE`` (a regular, non-raw
string rendered by :func:`render_starter_template`):

* every literal brace is doubled (``{{...}}``) and collapses to a single
  brace in the generated file — this is how ``{group:N}`` transform
  backreferences and ``{{token}}`` hook tokens end up in the file;
* ``{cwd}`` and ``{home}`` are the only single-brace placeholders and are
  substituted at write time;
* a regex escape wanted in the final YAML value (``\\d``) is written
  ``\\d`` in this source so the generated single-quoted YAML scalar
  keeps one backslash.
```

Add `from __future__ import annotations` after the module docstring (the
core-layer convention; the file currently lacks it).

Replace the source-comment + header opening (lines 20-27) with:

```text
# Template for a freshly-generated starter .profiles. `{cwd}` and `{home}`
# are replaced at write time with the current working directory and the
# current user's home folder.
STARTER_CONFIG_TEMPLATE = """# ProFiles — Starter Configuration
# ============================================================================
# This file was generated by ProFiles and is a ready-to-use baseline.
# Uncomment and edit anything you need — the recipes below are ready-to-adapt
# examples, and the `user_folders` group is active. A few ACTIVE values are
# opinionated starter choices, not the no-file defaults:
#   search_dir            no-file default ""      — this starter uses '{cwd}'
#   row_colors            no-file default []      — this starter ships TMP/DEV rules
#   search_exclude_dirs   no-file default [.git]  — this starter adds build/cache folders
#   configs               no-file default none    — this starter ships a fallback `base` (first, no match) plus an active `user_folders` group
#
```

Replace the SYNTAX placeholder note (current lines 50-51) with:

```text
#   * '{cwd}' and '{home}' were replaced at generation time by the current
#     working directory and the current user's home folder; edit them to any
#     absolute path.
```

Update the `defaults:` key comments:

- `extensions`: “Extension combobox presets (merged with per-config `extensions` — per-config items first).”
- `search_exclude_files`: “Per-config entries are merged (per-config first).”
- `search_exclude_dirs`: add “Per-config entries are merged (per-config first).”
- `max_search_depth`: “int, default 10 — recursive scan depth (1 = selected folder only; 2 = two levels below it).”

Replace the whole `CONFIGS` section — from its `# ====` header through the commented `production` block, stopping before the TIPS header — with the following rendered YAML. **In `template.py`, write `\\d` and `\\.` wherever this block shows `\d` / `\.`; every other brace stays literal.**

```yaml
# ============================================================================
# CONFIGS — named configurations. Each may `extends` another config.
# The name is the dict key. Auto-selection is driven by the `match` object —
# a config with `match.hostname: ["*"]` matches every machine: place it LAST
# so it does not shadow specific hostnames. A config with an EMPTY match
# never matches; it is the fallback when no other config matches — and only
# when it is FIRST.
#
# Keys (all optional; add `match` if you want auto-selection):
#   extends       name of another config to inherit from (lists are merged:
#                 local items first, then inherited items not already present)
#   match         auto-selection criteria object (see below)
#   scan          directory path(s) to scan for this machine (string or list;
#                 string is auto-coerced to a single-element list). Two or
#                 more paths appear as a "📁 name — N folders" group entry;
#                 selecting it scans every folder in one merged, deduped pass.
#   extensions    per-config Extension presets — MERGED with defaults
#                 (per-config items first, then defaults not already present)
#   filters       per-config Filter presets — MERGED with defaults
#   row_colors    per-config row-coloring rules — APPENDED to defaults and
#                 checked first
#   search_exclude_files  per-config file excludes — MERGED with defaults
#   search_exclude_dirs   per-config directory excludes — MERGED with defaults
#   max_search_depth      per-config depth OVERRIDE (1 = selected folder only;
#                 2 = two levels below it; default 10)
#
# match field (OR logic — any match in any field selects this config):
#   hostname      glob/regex patterns for the machine's hostname
#   ip            glob/regex patterns for the machine's IP address
#   path          glob/regex patterns for the directory being scanned
#   Patterns support glob wildcards (* ? [seq]) and regex (prefix with "re:").
#   Path patterns are cross-platform normalized (backslashes → forward slashes).
#   At startup ProFiles selects by hostname; `path` is used when a folder is
#   selected. `ip` is accepted but not applied at startup yet (issue #120).
#
# row_colors from the config whose `scan` path matches the selected
# directory are applied automatically, even if the hostname doesn't match.
#
# `base` is the match-less fallback and must stay FIRST. `user_folders` is
# ACTIVE but has no `match`, so it is never auto-selected: pick its
# "📁 user_folders — 3 folders" entry in the Directory field. Its paths were
# resolved from this user's home folder at generation time — replace them if
# you move the file. The remaining recipes are commented until you enable
# them.
# ============================================================================
configs:
  ## Fallback FIRST: no match block — used when no specific recipe matches.
  base:
    scan: '{cwd}'
    row_colors:
      - pattern: SPECIFIC
        color: "#FF0000"

  ## Single folder: type "downloads" in the Directory field (no group entry).
  # downloads:
  #   scan: '{home}/Downloads'
  #   max_search_depth: 1        # 1 = selected folder only
  #   extensions: [All, .pdf, .docx, .xlsx, .lnk, .txt]

  ## Multi-folder (ACTIVE): appears as a "📁 user_folders — 3 folders" group.
  user_folders:
    scan:
      - '{home}/Downloads'
      - '{home}/Desktop'
      - '{home}/Documents'
    max_search_depth: 2        # 1 = folder only; 2 = two levels below it
    search_exclude_dirs: [AppData, Library, node_modules, .venv]
    extensions: [All, .pdf, .docx, .xlsx, .lnk, .txt]
    filters: ["", PROD, DEV]

  ## Developer workspace: two roots, deeper scan, build/cache excludes.
  # dev:
  #   scan:
  #     - '{home}/Projects'
  #     - '{home}/src'
  #   max_search_depth: 4
  #   extensions: [All, .py, .ts, .tsx, .js, .json, .md, .toml, .yml]
  #   filters: ["", dev, test, "PROD -backup"]
  #   search_exclude_dirs: [.venv, node_modules, dist, build, target, coverage]

  ## Production station: hostname/path match, two roots, depth 5.
  # production:
  #   extends: base
  #   match:
  #     hostname: ['COMPUTER-1', 're:^WS-\d+$']
  #     ip: ['172.16.40.*', 're:^10\.0\.\d+\.\d+$']
  #     path: ["*/Engineering/*"]
  #   scan:
  #     - "Z:/Projects/Engineering"    # Windows mapped drive; on macOS/Linux
  #     - "Z:/Projects/Shared"         # use /mnt/share/... or /Volumes/share/...
  #   extensions: [.pdf, .docx, .lnk, .xlsx]
  #   filters: [tmp, dev, prod]
  #   row_colors:
  #     - pattern: PROD
  #       color: "#1565C0"
  #   search_exclude_files: ["*draft*", "*.bak"]
  #   search_exclude_dirs: [Archive*]
  #   max_search_depth: 5
```

Update the TIPS text:

- Replace the “`extensions` / `filters` in `defaults` are FALLBACKS only; a per-config entry overrides them” bullet with “`extensions` / `filters` in `defaults` are the base lists; a per-config entry is merged with them (per-config items first).”
- Add: “`user_folders` is active by default: pick its `📁 user_folders — 3 folders` entry in the Directory field to scan `Downloads`, `Desktop`, and `Documents` together (depth 2).”

Append the renderer after the template constant:

```python
def render_starter_template(*, cwd: str, home: str) -> str:
    """Render the starter template with YAML-safe substitutions.

    Args:
        cwd: Directory substituted for ``{cwd}`` (the default scan folder).
        home: Home directory substituted for ``{home}`` (user-folder recipes).

    Returns:
        Rendered starter ``.profiles`` text.
    """
    return STARTER_CONFIG_TEMPLATE.format(
        cwd=cwd.replace("'", "''"),
        home=home.replace("'", "''"),
    )
```

- [ ] **Step 8: Update `write_starter_config`** in `src/profiles/core/actions.py`

Change the import to `from profiles.core.config.template import render_starter_template` (drop `STARTER_CONFIG_TEMPLATE`). Add `home` to the signature after `cwd`:

```python
def write_starter_config(
    path: Path,
    *,
    cwd: Path | str | None = None,
    home: Path | str | None = None,
    logger: logging.Logger | None = None,
) -> ActionResult:
```

Update the docstring: the template embeds `str(Path.cwd())` (or `cwd`) as `search_dir`, and the current user's home (or `home`) in the `{home}` recipes. Replace the body lines:

```python
    target = Path(path)
    search_cwd = str(cwd) if cwd is not None else str(Path.cwd())
    search_home = Path(home).as_posix() if home is not None else Path.home().as_posix()
    body = render_starter_template(cwd=search_cwd, home=search_home)
```

- [ ] **Step 9: Run the targeted tests**

Run: `uv run pytest tests/core/config/test_template.py tests/core/test_actions.py tests/core/config/test_reader_robustness.py -q --no-cov`
Expected: PASS.

- [ ] **Step 10: Format and lint the changed Python files**

Run: `uv run ruff format src/profiles/core/config/template.py src/profiles/core/actions.py tests/core/config/test_template.py tests/core/test_actions.py tests/core/config/test_reader_robustness.py`
Then: `uv run ruff check src/profiles/core/config/template.py src/profiles/core/actions.py tests/core/config/test_template.py tests/core/test_actions.py tests/core/config/test_reader_robustness.py`
Expected: no errors.
Then: `uv run pylint src/profiles/core/config/template.py src/profiles/core/actions.py`
Expected: no new messages.

- [ ] **Step 11: Acceptance check for the rendered file**

Run:

```bash
uv run python -c "from pathlib import Path; from profiles.core.config.template import render_starter_template; body = render_starter_template(cwd=str(Path.cwd()), home=Path.home().as_posix()); assert '{cwd}' not in body and '{home}' not in body; print('placeholders resolved')"
```

Expected: `placeholders resolved`. The uncomment-and-validate behavior is covered by Step 1's tests.

---

### Task 2: Server template route renders `{home}`

**Files:**
- Modify: `src/profiles/server/routes/config.py:15` and `:365-384`
- Test: `tests/server/routes/test_config_editor.py:13`, `:40`, `:668-707`

**Interfaces:**
- Consumes: `render_starter_template(*, cwd: str, home: str) -> str` from Task 1.
- Produces: `POST /api/config/template` returns `{"content": ..., "filename": ".profiles"}` with no unresolved `{cwd}`/`{home}`.

- [ ] **Step 1: Write the failing server test** in `tests/server/routes/test_config_editor.py`

Replace the `STARTER_CONFIG_TEMPLATE` import with `render_starter_template`; change the validation fixture content to:

```python
"content": render_starter_template(cwd=str(tmp_path), home=str(tmp_path / "home")),
```

Add after `test_template_substitutes_active_directory`:

```python
@pytest.mark.anyio
async def test_template_substitutes_home(config_state: ServerState) -> None:
    """Verify the home placeholder is substituted and never leaked."""
    app = create_app(config_state)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post("/api/config/template")

    assert response.status_code == 200
    content = response.json()["content"]
    assert Path.home().as_posix().replace("'", "''") in content
    assert "{home}" not in content
```

- [ ] **Step 2: Run to verify failure**

Run: `uv run pytest tests/server/routes/test_config_editor.py::test_template_substitutes_home -q --no-cov`
Expected: FAIL — `{home}` is still in the response or the home path is absent.

- [ ] **Step 3: Implement the route change**

Import `render_starter_template` instead of `STARTER_CONFIG_TEMPLATE`. In `template_config_endpoint`, replace the final `return` with:

```python
    home = Path.home().as_posix()
    return {
        "content": render_starter_template(cwd=cwd, home=home),
        "filename": ".profiles",
    }
```

Update the docstring: “The two single-brace placeholders — `{cwd}` and `{home}` — are substituted with the active directory and the current user's home folder.”

- [ ] **Step 4: Run the server editor tests**

Run: `uv run pytest tests/server/routes/test_config_editor.py -q --no-cov`
Expected: PASS (including the existing template validation and active-directory tests).

- [ ] **Step 5: Format and lint**

Run: `uv run ruff format src/profiles/server/routes/config.py tests/server/routes/test_config_editor.py`
Then: `uv run ruff check src/profiles/server/routes/config.py tests/server/routes/test_config_editor.py`
Expected: no errors.

---

### Task 3: Sync the configuration-profile docs (EN/FR)

**Files:**
- Modify: `docs/configuration-profile.en.md:36, 70, 73-74, 119, 125, 140-145, 155`
- Modify: `docs/configuration-profile.fr.md:35, 69, 72-73, 118, 124, 139-144, 154`
- Modify: `docs/superpowers/specs/2026-11-30-starter-template-recipes-design.md` (verify the review-time revision)

**Interfaces:**
- No code interfaces. The contract is the semantic wording below; keep EN and FR aligned.

- [ ] **Step 1: Add the generation note** after the `--init` paragraph in both files

EN, after line 36:

```markdown
The generated starter substitutes two placeholders at creation time: `{cwd}` — the directory the file is created for — and `{home}` — the current user's home folder, written with forward slashes on every OS. Both become real absolute paths in the generated file.
```

FR, after line 35:

```markdown
Le starter généré remplace deux espaces réservés à la création : `{cwd}` — le répertoire pour lequel le fichier est créé — et `{home}` — le dossier personnel de l'utilisateur courant, écrit avec des barres obliques sur tous les systèmes. Les deux deviennent des chemins absolus réels dans le fichier généré.
```

- [ ] **Step 2: Correct the defaults table and glob-exclusion section**

EN:

- Line 70 `extensions`: “Extension combobox presets (fallback for `configs` sections)” → “Extension combobox presets — merged with per-config `extensions` (per-config items first)”.
- Line 73 `search_exclude_dirs` default `[.git, __pycache__]` → `[.git]`.
- Line 74 `search_exclude_files`: “Per-config entries are APPENDED.” → “Per-config entries are merged (per-config items first).”
- Line 119: replace “**Per-configuration appending** … Directory exclusion (`search_exclude_dirs`) is global only.” with:

```markdown
**Per-configuration merging**: both keys merge with their `defaults` list — per-config patterns come first, then default patterns not already present, so both sets apply.
```

FR:

- Line 69 `extensions`: “Présélections du combobox Extension (remplies par `configs`)” → “Présélections du combobox Extension — fusionnées avec les `extensions` par configuration (éléments par configuration d'abord)”.
- Line 72 `search_exclude_dirs` default `[.git, __pycache__]` → `[.git]`.
- Line 73: “Les motifs par configuration sont AJOUTÉS.” → “Les motifs par configuration sont fusionnés (éléments par configuration d'abord).”
- Line 118: replace “**Ajout par configuration** … L'exclusion de répertoires (`search_exclude_dirs`) est globale uniquement.” with:

```markdown
**Fusion par configuration** : les deux clés fusionnent avec leur liste `defaults` — les motifs par configuration d'abord, puis les motifs par défaut non déjà présents ; les deux jeux s'appliquent.
```

- [ ] **Step 3: Correct the `configs` parameter table**

EN lines 140-145:

- `extensions`: “Per-station Extension presets (overrides `defaults.extensions`)” → “Per-station Extension presets — merged with `defaults.extensions` (per-config items first)”.
- `filters`: same wording with `defaults.filters`.
- `search_exclude_files`: “APPENDED to `defaults.search_exclude_files`.” → “Merged with `defaults.search_exclude_files` (per-config items first).”
- `search_exclude_dirs`: “(overrides `defaults.search_exclude_dirs`)” → “(merged with `defaults.search_exclude_dirs`, per-config items first)”.
- `max_search_depth`: “Per-station maximum scan depth override (1 = selected directory only; ∞ = unlimited). Drives the UI Depth dropdown.” → “Per-station maximum scan depth override (1 = selected directory only; N = N levels below it; default 10). For a home-folder root keep it at 2 and exclude `AppData` (Windows) / `Library` (macOS). Drives the UI Depth dropdown.”

FR lines 139-144:

- `extensions`: “remplace `defaults.extensions`” → “fusionnées avec `defaults.extensions` (éléments par configuration d'abord)”.
- `filters`: same wording with `defaults.filters`.
- `search_exclude_files`: “AJOUTÉS à `defaults.search_exclude_files`.” → “Fusionnés avec `defaults.search_exclude_files` (éléments par configuration d'abord).”
- `search_exclude_dirs`: “(remplace `defaults.search_exclude_dirs`)” → “(fusionnés avec `defaults.search_exclude_dirs`, éléments par configuration d'abord)”.
- `max_search_depth`: mirror the EN depth/default/home-folder sentence.

- [ ] **Step 4: Correct the `match` semantics**

EN line 125: replace “(hostname, IP address, or filesystem path)” with “(hostname at startup; `path` when a directory is selected; IP criteria are accepted but not evaluated at startup yet)”.

EN line 129: replace “A configuration with `match.hostname: ["*"]` (or an empty `match` block) acts as a catch-all — place it **LAST** so it doesn't shadow specific hostnames.” with:

```markdown
A configuration with `match.hostname: ["*"]` matches every machine — place it **LAST** so it doesn't shadow specific hostnames. A configuration with **no** `match` block never matches; it is the fallback when no other configuration matches, and only if it is **FIRST**.
```

EN line 155: replace “matched against the current working directory path” with “matched against the directory being scanned. At startup, selection uses the hostname.”

FR line 124: replace “(nom d'hôte, adresse IP ou chemin de système de fichiers)” with “(nom d'hôte au démarrage ; `path` lorsqu'un répertoire est sélectionné ; les critères IP sont acceptés mais pas encore évalués au démarrage)”.

FR line 128: replace “Une configuration avec `match.hostname: ["*"]` (ou un bloc `match` vide) agit comme un piège universel — placez-la **DERNIÈRE** pour qu'elle ne masque pas les correspondances spécifiques.” with:

```markdown
Une configuration avec `match.hostname: ["*"]` correspond à toutes les machines — placez-la **DERNIÈRE** pour qu'elle ne masque pas les correspondances spécifiques. Une configuration **sans** bloc `match` ne correspond à aucune machine ; elle sert de repli lorsqu'aucune autre configuration ne correspond, et uniquement si elle est **PREMIÈRE**.
```

FR line 154: replace “correspondant au chemin du répertoire de travail courant” with “correspondant au répertoire en cours de scan. Au démarrage, la sélection utilise le nom d'hôte.”

- [ ] **Step 5: Confirm the spec ordering and status**

The spec was revised during plan review. Verify `docs/superpowers/specs/2026-11-30-starter-template-recipes-design.md` says `- **Status**: approved 2026-11-30 — issue #259; revised: match-less \`base\` first`; its Goals/Non-goals say match-less `base` first; its recipe block matches Task 1 Step 7; and its Tests list the `base, downloads, user_folders, dev, production` order. Fix any drift; do not reintroduce “base last”.

- [ ] **Step 6: Verify docs consistency**

Run: `git diff --check -- docs/configuration-profile.en.md docs/configuration-profile.fr.md docs/superpowers/specs/2026-11-30-starter-template-recipes-design.md`
Expected: no whitespace errors.
Run: `rg -n "overrides .*defaults|remplace .*defaults|global only|globale uniquement" docs/configuration-profile.en.md docs/configuration-profile.fr.md`
Expected: no matches for the edited keys (other unrelated matches, if any, are reviewed by hand).

---

### Task 4: Full verification

**Files:** none (verification only).

- [ ] **Step 1: Run the full test suite with coverage**

Run: `uv run pytest -q`
Expected: PASS, coverage ≥ 85%.

- [ ] **Step 2: Run the repository-wide linters**

Run: `uv run ruff format --check .`
Then: `uv run ruff check .`
Then: `uv run pylint src/profiles/core --fail-under=9.88`
Expected: all clean.

- [ ] **Step 3: Manual end-to-end render**

Run in a temporary directory:

```bash
uv run python -c "from pathlib import Path; from profiles.core.actions import write_starter_config; p = Path('starter-check/.profiles'); p.parent.mkdir(exist_ok=True); r = write_starter_config(p); print(r.status); body = p.read_text(); assert '{cwd}' not in body and '{home}' not in body; print('ok')"
```

Expected: `ActionStatus.SUCCESS` and `ok`; delete `starter-check/` afterwards.

---

## Self-Review

- **Spec coverage:** header truthfulness (Task 1 Step 7), four recipes (Task 1 Step 7), base-first fallback/order (Task 1), regex quoting (Task 1), renderer + escaping (Task 1), `write_starter_config` default home (Task 1), server route (Task 2), docs EN/FR + spec status (Task 3), tests (Tasks 1-2), acceptance (Task 4). Non-goals (no `~` expansion, no schema change, empty matching guide) are in Global Constraints.
- **Type consistency:** `render_starter_template(*, cwd: str, home: str)` is consumed unchanged by both `write_starter_config` and the server route; `write_starter_config` keeps `home` keyword-only with a `None` default.
- **Review Focus:** each of the five failure modes has a named test in Task 1 or Task 2.
- **Proportion:** the plan includes the exact template copy and test assertions the spec fixes; implementation bodies stay as signatures/instructions.
