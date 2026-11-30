# Starter Template Recipes and `{home}` Placeholder — Design

- **Date**: 2026-11-30
- **Status**: approved 2026-11-30 — issue #259; revised: match-less `base` first, active `user_folders` group
- **Chosen approach**: B — `{home}` template placeholder + full recipe set
  (user choice, 2026-11-30)

## Intent

The starter `.profiles` is the first documentation most users read, but it
currently teaches less than the product can do and contains examples that do
not work as written:

- the active `base` config is a `hostname: ["*"]` catch-all placed **first**,
  so it shadows every specific config after it (the commented `production`
  example can never auto-select);
- the commented `production` regexes use double-quoted YAML, which fails with
  `unknown escape character 'd'` once uncommented;
- the comments say per-config lists **override** defaults when they are
  actually **merged**;
- `max_search_depth: 2` is not explained, and no recipe shows a safe depth
  cap for user folders;
- no recipe shows a multi-folder scan on generic user folders
  (`Downloads`, `Desktop`, `Documents`) in a cross-platform way.

This design makes the starter a truthful, copy-paste-safe teaching document:
generic per-machine recipes, multi-folder scans, depth caps, merge semantics,
and one `{home}` placeholder rendered to the current user's home at generation
time.

## Goals

- Add four compact recipes:
  - `user_folders` — **active by default**: `Downloads` + `Desktop` +
    `Documents`, depth 2, cache excludes;
  - `downloads` — commented single folder, depth 1 (root only);
  - `dev` — commented two project roots, depth 4, code extensions, build
    excludes;
  - `production` — commented hostname/IP/path match, two roots, depth 5, row
    colors.
- Keep the three specialised recipes commented; `base` (first, no `match`) and
  `user_folders` stay active. `user_folders` has no `match`, so startup still
  selects `base`; the group is available in the Directory field.
- Put a match-less `base` **first** as the fallback and explain
  first-match/fallback order.
- Render `{home}` from `Path.home()` at write time, using forward slashes for
  readability on every OS.
- Fix the documented merge/order semantics and the YAML quoting of regex
  examples.
- Add regression tests that uncomment the recipe block and validate it,
  including the fallback order and the regex quoting.

## Non-goals

- No `~` expansion in `scan:` paths (approach C). That remains a separate,
  larger improvement; the template cannot rely on it yet.
- No new YAML keys or schema changes.
- No change to startup auto-selection beyond making `base` the first,
  match-less fallback; the active `user_folders` group has no `match`, so it is
  never auto-selected.
- No fill of `docs/configuration-matching-guide.fr.md` (currently a tracked
  0-byte file); that is a separate docs task.
- No per-OS absolute duplicate blocks (approach A); `{home}` covers the
  generated-file case without three near-identical recipes.

## Anti-goals

- A recipe that produces invalid YAML when uncommented.
- A `base` config that shadows a specific hostname/IP config.
- A generated file containing an unresolved `{cwd}` or `{home}`.
- A home-root recipe that silently walks `AppData`/`Library` caches.
- A template that claims active values are the no-file defaults when they are
  not.

## Approaches Considered

| Approach | Why not chosen |
| --- | --- |
| **A. Per-OS absolute blocks** — three commented Windows/macOS/Linux variants | Works today with zero code changes, but triples the recipe block, invites copy-paste mistakes, and goes stale when a username changes. |
| **B. `{home}` placeholder (chosen)** | One recipe block; the generated file has real absolute paths for the current machine; only a small rendering change (`write_starter_config` + server template route + tests). The file is machine-specific, which is already true of per-machine configs. |
| **C. `~` expansion in `scan:`** | The most portable for hand-edited configs and consistent with typed directories, but requires scanner/matcher/selection changes, docs and tests. Deferred; the template can switch to `~` later if C lands. |

## Template Changes

### Header and truthful defaults

Replace the current "Every ACTIVE key matches the default value" claim with a
statement that the starter is a ready-to-use baseline and that a few active
values are opinionated starter choices (`search_dir`, `row_colors`,
`search_exclude_dirs`, and the `base` config). Add the no-file default next to
each affected key:

- `search_dir`: no-file default `""`; this starter uses `'{cwd}'`.
- `row_colors`: no-file default `[]`; this starter ships TMP/DEV examples.
- `search_exclude_dirs`: no-file default `[.git]`; this starter adds common
  build/cache folders.
- `configs`: no-file default none; this starter ships a fallback `base`
  (first, no `match`) plus an active `user_folders` group.

### Recipes

Only `base` and `user_folders` are active in the generated file; the other
recipes are **comments**. Uncommenting the remaining `# ` lines must yield
valid YAML. Prose lines use `##` so the same uncommenting test leaves them as
comments. The snippet is the **rendered** YAML (regex values have one
backslash); the Python source needs `\\d` for each `\d`.

```yaml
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

  ## Production station: hostname/IP/path match, two roots, depth 5.
  # production:
  #   extends: base
  #   match:
  #     hostname: ['COMPUTER-1', 're:^WS-\d+$']
  #     ip: ['172.16.40.*', 're:^10\.0\.\d+\.\d+$']
  #     path: ["*/Engineering/*"]
  #   scan:
  #     - "Z:/Projects/Engineering"
  #     - "Z:/Projects/Shared"
  #   extensions: [.pdf, .docx, .lnk, .xlsx]
  #   filters: [tmp, dev, prod]
  #   row_colors:
  #     - pattern: PROD
  #       color: "#1565C0"
  #   search_exclude_files: ["*draft*", "*.bak"]
  #   search_exclude_dirs: [Archive*]
  #   max_search_depth: 5
```

Notes baked into the surrounding comments:

- `scan` with two or more folders appears as a `📁 name — N folders` group in
  the Directory field; selecting it scans all folders in one merged, deduped
  pass. Missing folders are named in a warning; watch mode watches every
  existing folder.
- A single-folder config has no group entry; type its name in the Directory
  field (or pick its path entry).
- `max_search_depth`: 1 = selected folder only; 2 = two levels below it;
  default 10. For a home root, keep it at 2 and exclude `AppData` (Windows)
  and `Library` (macOS); prefer the three user folders over the home root.
- `extensions`, `filters`, `search_exclude_dirs`, and `search_exclude_files`
  are **merged** with `defaults` (per-config items first). `max_search_depth`
  is a per-config **override**. `row_colors` are per-config first, then
  defaults; first match wins.
- `base` has **no `match` block**: it never matches, so it cannot shadow a
  specific recipe. It is the selector's first-config fallback and must stay
  **first**; a `match.hostname: ["*"]` catch-all, if used instead, must stay
  last.
- `user_folders` is active but has **no `match`**, so it is never
  auto-selected at startup; pick its group entry in the Directory field.
  `base` remains the startup fallback.
- `match.path` is matched against the directory being scanned; startup
  auto-selection supplies only the hostname (IP/path are empty at startup;
  see issue #120).

### `{home}` rendering

Add a shared renderer in `src/profiles/core/config/template.py`:

```python
def render_starter_template(*, cwd: str, home: str) -> str:
    """Render the starter with YAML-safe single-quoted substitutions."""
    return STARTER_CONFIG_TEMPLATE.format(
        cwd=cwd.replace("'", "''"),
        home=home.replace("'", "''"),
    )
```

- `write_starter_config(path, *, cwd=None, home=None, logger=None)` gains
  `home`; default is `Path.home().as_posix()` (forward slashes on Windows,
  unchanged on macOS/Linux).
- `propose_config_creation` in `loader.py` and `propose_creation` in
  `launch/creation.py` keep calling `write_starter_config` without `home`;
  the default applies.
- `POST /api/config/template` passes
  `home=Path.home().as_posix()` to the renderer.
- Update the template docstring: two single-brace placeholders, `{cwd}` and
  `{home}`; everything else stays doubled.

### Docs sync

- `docs/configuration-profile.en.md` and `.fr.md`:
  - add the `{cwd}` / `{home}` generation note;
  - change per-config `extensions` / `filters` / `search_exclude_dirs` from
    "overrides"/"global only" to **merged**;
  - correct the `search_exclude_dirs` no-file default to `[.git]`;
  - describe `match.path` as the scanned directory (startup uses the
    hostname; IP/path are not supplied at startup yet);
  - add the depth-2 home-folder guidance next to `max_search_depth`.
- `docs/configuration-matching-guide.fr.md` stays out of scope (empty file).

## Tests

- `tests/core/config/test_template.py`
  - every `.format(cwd=...)` becomes `render_starter_template(...)` or
    `.format(cwd=..., home=...)`;
  - assert `{home}` is documented and substituted;
  - uncomment the remaining recipe lines (leaving `##` prose as comments),
    parse with `yaml.safe_load`, validate with `AppConfigYaml`, and assert the
    recipe order `base, downloads, user_folders, dev, production` plus
    `base.match.hostname == []`;
  - assert the active template parses to `base` + `user_folders` and that
    `user_folders.scan` holds the three rendered home paths;
  - assert `production.match.hostname` contains the single-backslash regex
    (the double-quote regression);
  - load the uncommented config with `ConfigReader.from_content` and assert
    `select_active_configuration(cfg, "COMPUTER-1", "", "").name ==
    "production"` (the base-first ordering regression), plus fallback to
    `base` for an unmatched hostname.
- `tests/core/test_actions.py`
  - custom `home=` is embedded in the written file;
  - a home path containing an apostrophe is YAML-safe.
- `tests/server/routes/test_config_editor.py`
  - starter-validation fixture passes `home=`;
  - `POST /template` substitutes `{home}` with `Path.home().as_posix()` and
    leaves no placeholder;
  - existing `{cwd}` substitution test stays.
- `tests/core/config/test_reader_robustness.py`
  - the existing `{cwd}` quote assertions stay; add `{home}`.
- Any other live `.format(cwd=...)` call site found by
  `rg "STARTER_CONFIG_TEMPLATE\.format"` is updated. Historical
  `docs/superpowers/plans/` files are not rewritten.

## Acceptance Criteria

- `python -m profiles --init` writes a file that `ConfigReader` parses and
  that contains no `{cwd}` or `{home}` placeholder.
- `user_folders` is active in the generated file and appears as a
  `📁 user_folders — 3 folders` group; it is not auto-selected at startup.
- Uncommenting the remaining recipe lines yields valid YAML; `production`
  wins over `base` for `COMPUTER-1` even though `base` is first; an unmatched
  machine falls back to `base`; the regex values survive YAML parsing.
- The active template still validates clean through
  `POST /api/config/validate`.
- `ruff format`, `ruff check`, pylint (`src/profiles/core` ≥ 9.88), and the
  targeted pytest files pass; full suite remains green.

## Calls Made

1. Use `Path.home().as_posix()` so generated recipes read `C:/Users/...` on
   Windows instead of mixed separators.
2. Escape `'` as `''` in both placeholders; the template only interpolates
   them inside single-quoted YAML scalars.
3. Keep the three specialised recipes commented; keep `base` first and
   match-less (the fallback) and `user_folders` active as a ready-to-use
   group. `user_folders` has no `match`, so startup still selects `base` and
   no specific recipe is shadowed.
4. Use `##` for prose inside the uncommentable block so the "uncomment and
   validate" test can stay a true test.
5. Keep `production` on `Z:/...` as a mapped-drive example and add a comment
   that it should become `/mnt/share/...` or `/Volumes/share/...` on
   macOS/Linux.
6. Add a fourth `downloads` recipe to show a single-folder config and
   depth 1; the three-folder `user_folders` recipe covers the group case.
7. Revised after review: `base` is **first and match-less** (the selector's
   first-config fallback), not a last-place `hostname: ["*"]` catch-all. The
   recipes follow it, and the docs explain both ordering rules.

## Left to the Builder

- Exact wording and spacing of the recipe prose; keep the block compact.
- Whether `render_starter_template` is re-exported from
  `profiles.core.config` / `profiles.core`; the server may import the module
  directly.
- Exact line edits in the two configuration-profile docs; the semantic
  changes above are the contract.
- Test placement for the renderer escaping case (template tests vs action
  tests).
