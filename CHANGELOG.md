# Changelog

All notable changes to ProFiles are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Removed

- **`recursive_search` configuration key** (issue #253): removed outright
  after the #240 deprecation — `max_search_depth` is now the sole scan-depth
  and recursion control on every surface (`depth > 1` ⇔ recursive;
  `1` = selected directory only). The CLI headless scan derives recursion
  from the resolved depth, so sites that relied on the flat-by-default
  behavior must set `max_search_depth: 1`. Barcode payloads switch from the
  `recursive` flag to `depth=N`; labels carrying the legacy flag are ignored.
  `SCAN_COMPLETE` (and the metrics dict) logs `depth=N` instead of the
  `recursive` boolean.

### Added

- **Per-user configuration path policy** (issue #191): launcher-style
  launches (Start Menu, pinned taskbar, `.desktop` entries — any process
  whose CWD is System32, the home folder, an install/runtime directory,
  or a mounted-volume root such as a macOS DMG) no longer propose
  creating `.profiles` in a system directory. The proposal targets
  `~/.profiles/.profiles` (next to `profiles.log`), every later launch
  loads that per-user default automatically, terminal/project launches
  keep their current behavior, and no code path ever proposes an
  existing directory as the configuration file. New
  `profiles.core.paths` module is the single source of truth for these
  user-level locations.
- **Windows installer polish**: the MSI now creates a desktop shortcut, asks
  per-user vs per-machine at install time, and shows a proper finish page
  ("Launch ProFiles" checkbox plus Documentation / What's new links).
- **"Add ProFiles to PATH" install option** (checked by default, both
  scopes): `profiles --headless` works from any new terminal after a
  default install; the entry is removed on uninstall. Silent installs keep
  working (`/qn`) and opt out via `msiexec /i ProFiles-<version>.msi /qn
  OPTION_ADD_TO_PATH=0`.
- **Branded installer**: the welcome dialog and page banners now use the
  ProFiles brand art (indigo-violet gradient) instead of the stock WiX look.

### Fixed

- **Config picker mode follows the entry point** (issue #192): with no
  active configuration, the editor's **Load config file…** and the file
  list's **Choose configuration** buttons now open the picker in Load
  mode; only the first-run auto-prompt still opens Create mode.

### Changed

- **Loopback-only by default**: the web server now binds `127.0.0.1` on launch
  (`--host 127.0.0.1` is the default); use `--host 0.0.0.0` to pre-enable LAN
  serving, or flip it at runtime with the new **LAN** toggle in the status
  bar. Console banners only advertise `Network:` URLs when the bind actually
  exposes the network.

## [0.11.0-rc.2] - 2026-11-02

### Added

- **Workflow `if:` condition grammar** (#8): hook-step conditions accept
  `env:VAR`, `env:VAR=value`, and now `env:VAR!=value`, `file:PATH` and
  `!COND` negation. Conditions are token-substituted (`{{path}}`,
  `{{dir}}`, `{{filename}}`, `{{date}}`, `{{output}}`, …) before
  evaluation, in both the engine and the web session runner;
  unrecognized syntax now skips the step with a debug log instead of
  failing silently.
- **Post-launch phase hooks** (#9): workflow steps accept a
  `phase: pre | post` key (default `pre`; `replace` + `phase: post` is
  rejected by schema and model validation). Post steps run in a second
  pass after a successful OS launch; abort paths and failed launches
  skip them. The web session runner reorders steps pre→post with an
  explicit launch point, and `WORKFLOW_STEP` telemetry now carries
  `phase="pre|post"`.
- Web: a workflow session aborts when the runner modal is closed (#24),
  and the step message is shown before the command box in the runner
  panels (#20).

### Security

- Token values spliced into hook commands are shell-quoted, closing a
  command-injection vector in workflow `run`/`check`/`replace` steps
  (#27).

### Fixed

- **Web UI: mapped network drive paths keep their configured drive letter**
  (#25). The web server canonicalized every user-supplied path with
  `Path.resolve()`, which on Windows rewrites a mapped network drive
  (`M:/projects`) to its UNC target (`\\server\share\projects`). Scan
  roots, result rows, workflow `{{path}}`/`{{dir}}` hook tokens, the final
  OS launch, reveal/open-folder/terminal actions, barcode QR payloads and
  the directory picker all showed the UNC form even though the
  configuration defined `M:/`. User-facing paths are now normalized with a
  new `profiles.utils.normalize_user_path()` helper (`expanduser` +
  `os.path.normpath`, never `resolve()`); `resolve()` remains only where
  physical identity matters (scan dedup, config discovery, instance
  handoff). The desktop flow was already correct, so both front-ends now
  behave consistently.
- Workflow engine and runner: `ask:` skip answers affect only the current
  step and `{{output}}` resolves in web prompts (#21, #23); the
  notify-message gate runs once and renders above the ask dialog (#22);
  session abort on modal close is wired on both the core and web paths
  (#24); the command box is surfaced in the interactive runner panels and
  tokens resolve in the replace step's final message (#20).
- Web UX and bugs: overlay layering on scaled displays with
  tooltip/combobox conflicts and keyboard guards (#53, #55, #56, #57,
  #58, #59, #60, #62, #63); desktop-shell deletes and QR save, scan
  races, load-more loop and silent failures (#31, #32, #33, #34, #35).
- Quick wins: env-dependent test stabilisation, theme default,
  packaging and docs corrections (#36, #37, #38, #47).

### Docs

- AGENTS.md rewritten for the current architecture (#46); config guide
  fixes — uncopyable YAML examples, phantom `defaults` keys,
  `pc_hostname` advice (#44); install docs corrected — AppImage claims,
  uninstall name, PyPI install demotion (#45).

## [0.10.0] - 2026-10-28

### Breaking changes

- **Workflow hooks schema**: the overloaded `content:` step key is replaced
  by two purpose-specific keys, valid on every step type — `command:`
  (shell command template, required for `run`/`run_after`/`replace`/`check`)
  and `message:` (Markdown message, required for `notify`, optional
  elsewhere). There is **no legacy alias by design**: a `.profiles` file
  still using `content:` fails schema validation with the generic
  unknown-key error. See the "Migrating from `content:`" section in
  `docs/hooks-guide.en.md` (also available in French).
- The `{{content}}` token is removed; use `{{command}}` / `{{message}}`
  (both brace forms accepted). These resolve to the current step's
  command / message, usable in any step text including `ask:` prompts.
- `WorkflowStep` programmatic construction now raises `ValueError` on the
  same invalid combinations the schema rejects (`notify` without
  `message`, command steps without `command`).

### Added

- A `run`/`check`/`replace`/`run_after` step can now talk to the user:
  its `message:` is shown as a non-blocking notice (web UI notification;
  headless: stdout), or rendered above the `ask:` question in the same
  Yes/Skip/No dialog when both keys are present. Command execution,
  return-code/timeout/`on_failure`/`wait`/`run_after` semantics are
  unchanged.
- YAML `if:` condition keys on workflow steps are now honored (the key
  previously never reached the engine); the schema rejects unknown step
  keys.
- **Command output capture** (#7): blocking command steps
  (`run` with `wait: true`, `check`, `replace`) capture the combined
  stdout + stderr (locale-decoded, tail-bounded to ~4 KB). A new
  per-step `output: hide | show | fail_only` key controls display
  (default `hide`), the `{{output}}` token makes the most recent
  captured output referenceable from any later step text, and failing
  steps now report `Step failed (rc=<code>)` plus a `Last output:`
  block when configured to show it. Captured output is also logged as
  a `COMMAND_OUTPUT` event in profiles.log (web log viewer) and
  rendered in the web Workflow Runner below the completion banner.
  Blocking children consequently no longer stream their output into
  the ProFiles console (documented behavior change).

## [0.9.0] - 2026-10-25

Release candidate for 1.0.0. First release under Semantic Versioning
(previously calendar-versioned, last CalVer release: 2026.8.0).

### Added

- Native installers built and published from the `v*` tag pipeline:
  Windows MSI, macOS DMG, Linux `.deb` (Briefcase 0.4.x). AppImage is
  not shipped: its Briefcase backend is currently broken upstream
  (template/cookiecutter 2.7 incompatibility) and deprecated in favour
  of system packages.
- SHA256 checksums generated for every release artifact.
- Release guard validating the tag is SemVer and matches
  `[project].version`.
- `*.profiles` launch-handoff document type registered by the native
  installers on every platform.

### Changed

- Version numbering migrated from CalVer (`2026.8.0`) to SemVer;
  `0.9.0` is the release candidate of `1.0.0`.
- The application version is centralized on `[project].version` in
  `pyproject.toml`: Briefcase inherits it via PEP 621 metadata, the web
  UI receives it at build time, and CI enforces lockfile consistency
  (`uv sync --locked`).
- The web (React) front-end is the default UI; the Tkinter front-end is
  deprecated and kept for developer use only.

### Fixed

- `profiles.__version__` resolution prefers the canonical distribution
  name (`profiles-app`) so stale legacy metadata can no longer shadow
  the installed version.
- Web header version fallback is injected at build time instead of a
  hardcoded string.
- Release workflow hardening: single fan-in release job (no concurrent
  release creation, no partial releases on platform failure),
  unattended packaging (`--no-input`), per-platform interpreter pinning,
  and linuxdeploy downloaded on demand.
