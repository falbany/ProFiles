# .profiles Configuration File

> 🏠 **[Documentation Home](./README.md)** | 
> 📦 **[Installation](./installation-guide.en.md)** | 
> ⚙️ **Configuration** | 
> 🔧 **[Hooks](./hooks-guide.en.md)** | 
> 📊 **[Dynamic Columns](./columns-guide.en.md)** | 
> 🚀 **[Advanced Guide](./advanced/advanced-guide.en.md)** | 
> 🇫🇷 **[Version Française](./configuration-profile.fr.md)**

---

## Overview

The `.profiles` file is a **YAML-format** configuration file that customizes ProFiles's behavior. This file is searched for starting from the current working directory (CWD) and descending into subdirectories. The first match found is used. The CWD tree is skipped when the CWD carries no launch information — a Start-Menu/launcher start inherits `System32`, the home folder, the interpreter/app install directory, or a mounted-volume root (e.g. running the app from a macOS DMG) — and the per-user default `~/.profiles/.profiles` is loaded when it exists instead.

If no `.profiles` file is found:

- In interactive mode (web UI, desktop or browser): ProFiles proposes to create a default configuration file — in the project folder for a terminal launch, in `~/.profiles` for a launcher-style launch
- In headless mode: ProFiles uses default values identical to those presented in this document

## Creating the Configuration File

### Method 1: Automatic Proposal (Interactive Mode)

On first launch in interactive mode (web UI in the PyWebView shell or browser), if no `.profiles` file is found, ProFiles proposes to create a default configuration file in the current working directory. When that directory carries no launch information (a Start-Menu shortcut, a launcher with an empty "Start in" field, a Finder/dock launch), the proposal targets `~/.profiles/.profiles` instead — the same folder as `profiles.log` — so nothing is ever written into a system directory, and every later launch loads that per-user default automatically.

On macOS, Finder and Dock launches inherit no working directory, so ProFiles adopts the **front Finder window's folder** as the launch folder: with a project folder open, the proposal targets that project; with an unrelated but ordinary folder frontmost (for example the one holding the DMG installer), that folder is proposed instead. Close unrelated windows before launching, or click the picker's **Home** button to target `~/.profiles`.

### Method 2: Command Line

```bash
python -m profiles --init
```

This command creates a `.profiles` file with default values in the current working directory. The same starter content is also available in the web UI via the configuration editor's **New** button (see [Configuration Editor](#configuration-editor-web-ui)).

The generated starter substitutes two placeholders at creation time: `{cwd}` — the directory the file is created for — and `{home}` — the current user's home folder, written with forward slashes on every OS. Both become real absolute paths in the generated file.

### Method 3: Manual Creation

Create a file named `.profiles` in your working directory and copy the template content below into it.

## File Structure

The file uses standard **YAML format** with hierarchical keys. All keys are **case-insensitive**.

### Top-Level Keys

- `version` — Configuration schema version (currently `1`)
- `defaults` — Global configuration inherited by all machine-specific configs
- `columns` — Dynamic column definitions for filename metadata extraction
- `hooks` — Execution hooks for file launches (before/after/confirm/abort/instead)
- `configs` — Machine-specific configurations (named dictionary)

---

## `defaults` Section — Global Configuration

This section defines default parameters applicable to all machines.

### Parameters

| Key                   | Type               | Default              | Description                                                                                                                                                       |
| --------------------- | ------------------ | -------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `title`               | string             | `""`                 | Custom title appended to main window                                                                                                                              |
| `gui_auto_launch`     | bool               | `true`               | Show GUI on `python -m profiles`                                                                                                                                |
| `close_after_execute` | bool               | `false`              | Close window after successful launch                                                                                                                              |
| `theme`               | enum               | `"auto"`             | UI theme: `"light"`, `"dark"`, or `"auto"` (Material Design 3; the web UI resolves `"auto"` and unknown values to dark)                                                                                                       |
| `language`            | enum               | `"en"`               | GUI language: `"en"` (English) or `"fr"` (French); toggled from the status-bar language button (cycles en → fr → en)                                                  |
| `search_dir`          | string             | `""`                 | Default search directory for Directory field                                                                                                                      |
| `extensions`          | array of strings   | `[All, .lnk]`        | Extension combobox presets — merged with per-config `extensions` (per-config items first)                                                                         |
| `filters`             | array of strings   | `["", PROD, DEV]` | Filter combobox presets ("" = show all files)                                                                                                                     |
| `row_colors`          | array of objects   | `[]`                 | Generic row-coloring rules applied to ALL configurations. Each object has `pattern` (string) and `color` (#RRGGBB)                                                |
| `search_exclude_dirs` | array of strings   | `[.git]`             | Directory basenames (case-insensitive glob patterns) skipped during recursive scan. Supports `*`, `?`, `[seq]` wildcards (`*tmp`, `node_modules`, `Debug*`, etc.). Per-config entries are merged (per-config first). |
| `search_exclude_files` | array of strings | `[]`                 | File basenames (case-insensitive glob patterns) skipped during scan. Applies to recursive AND non-recursive scans. Same wildcard syntax as `search_exclude_dirs` (`*backup*`, `~$*`, `*.tmp`). Per-config entries are merged (per-config first). |
| `max_search_depth`    | integer            | `10`                 | Maximum scan depth (1 = selected directory only; N = N levels below the root; ∞ = unlimited). Drives the UI Depth dropdown (options 1 to max(configured, 25), plus ∞) |
| `verbose`             | enum               | `"INFO"`             | Logging verbosity: `"DEBUG"` | `"INFO"` | `"WARNING"` | `"ERROR"` | `"CRITICAL"`                                              |
| `scan_metrics`        | bool               | `false`              | Log performance metrics after each scan                                                                                                                           |

### Accepted Boolean Values

YAML standard: `true` / `false` / `yes` / `no` / `1` / `0` / `on` / `off`

### Example `defaults` Configuration

```yaml
defaults:
  title: "My Project"
  gui_auto_launch: true
  close_after_execute: false
  theme: dark
  language: en
  search_dir: "C:/Users/YourName/Workspace"
  extensions: [All, .lnk, .pdf, .docx]
  filters: ["", PROD, DEV, DEV]
  row_colors:
    - pattern: PROD
      color: "#1565C0"
    - pattern: DEV
      color: "#757575"
    - pattern: TMP
      color: "#BAC015"
  search_exclude_dirs: [.git, tmp, Obsolete, Debug, __pycache__, node_modules]
  search_exclude_files: ["*backup*", "~$*", "*.tmp"]
  verbose: INFO
  scan_metrics: false
```

### Glob Exclusion (`search_exclude_dirs` / `search_exclude_files`)

Both keys accept case-insensitive glob patterns with `*`, `?`, `[seq]` wildcards (via Python's `fnmatch`).

| Key | Scope | Default | Example |
| --- | --- | --- | --- |
| `search_exclude_dirs` | Directory basenames skipped during **recursive** scan | `.git` | `node_modules`, `Debug*`, `*tmp` |
| `search_exclude_files` | File basenames skipped during scan (**recursive and non-recursive**) | `""` | `*backup*`, `~$*`, `*.tmp` |

> **⚠️ Always quote globs in YAML** : an unquoted list item starting with `*` (e.g. `[*backup*, *.tmp]`) is parsed as a YAML **alias**, not a string — the file fails to load with `found undefined alias 'backup*'`. Write `["*backup*", "*.tmp"]` instead. The same rule applies to any value starting with `*`.

**Per-configuration merging**: both keys merge with their `defaults` list — per-config patterns come first, then default patterns not already present, so both sets apply.

---

## `configs` Section — Per-Machine Configurations

This section is a dictionary where each key is a named configuration. ProFiles auto-selects the configuration whose `match` criteria matches the local runtime environment. All three criteria participate in selection — whenever a configuration file is launched or loaded into the running instance, not only at process startup: hostname, IP, and path (see the [`match` field](#match-field) below).

Matching uses **OR logic**: if any pattern in any `match` field matches, the configuration is selected. Patterns support glob wildcards (`*`, `?`, `[seq]`) and regex (prefix with `re:`). Matching is case-insensitive.

A configuration with `match.hostname: ["*"]` matches every machine — place it **LAST** so it doesn't shadow specific hostnames. A configuration with **no** `match` block never matches; it is the fallback when no other configuration matches, and only if it is **FIRST**.

Configurations can `extend` another configuration to inherit settings. Lists are merged: local items first, then inherited items not already present.

### Parameters

| Key           | Type               | Required | Description                                                       |
| ------------- | ------------------ | -------- | ----------------------------------------------------------------- |
| `extends`     | string             | No       | Name of another config to inherit from                           |
| `match`       | object             | No       | Auto-selection criteria (see below)                              |
| `scan`        | string or array    | No       | Directory path(s) to scan for this machine. Single string is auto-coerced to a list. A list with more than one folder appears as a group entry in the Directory field (see [Multi-Folder Configurations in the Directory Field](#multi-folder-configurations-in-the-directory-field)). |
| `extensions`  | array of strings   | No       | Per-station Extension presets — merged with `defaults.extensions` (per-config items first)  |
| `filters`     | array of strings   | No       | Per-station Filter presets — merged with `defaults.filters` (per-config items first)        |
| `row_colors`  | array of objects   | No       | Configuration-specific coloring rules. APPENDED to `defaults.row_colors` and checked first |
| `search_exclude_files` | array of strings | No | Per-station file exclusion patterns. Merged with `defaults.search_exclude_files` (per-config items first). Same wildcard syntax. |
| `search_exclude_dirs` | array of strings | No | Per-station directory exclusion patterns (merged with `defaults.search_exclude_dirs`, per-config items first). |
| `max_search_depth`    | integer            | No       | Per-station maximum scan depth override (1 = selected directory only; N = N levels below it; default 10). For a home-folder root keep it at 2 and exclude `AppData` (Windows) / `Library` (macOS). Drives the UI Depth dropdown. |

### `match` Field

The `match` field is an object with three optional list properties. Any single match in any field is sufficient (OR logic):

| Sub-key   | Type           | Description                                                                 |
| --------- | -------------- | --------------------------------------------------------------------------- |
| `hostname` | list of strings | Glob/regex patterns matched against the machine's hostname (case-insensitive) |
| `ip`       | list of strings | Glob/regex patterns matched against the machine's outbound IP address (case-insensitive). The IP is probed only when some configuration declares an `ip` criterion |
| `path`     | list of strings | Glob/regex patterns for paths that must exist on the machine — matched against the configured scan folders, `search_dir` and the working directory (cross-platform normalized). Also matched against the directory being selected in the UI |

**Pattern syntax:**
- **Glob**: `WORKSTATION-*`, `10.0.0.*`, `/projects/*` — uses `fnmatch` with case-insensitive matching
- **Regex**: Prefix with `re:` — e.g. `re:^192\.168\.\d+\.\d+$`, `re:^/projects/.*$`
- **Path normalization**: Paths are normalized via `os.path.normpath` + `os.path.expanduser`, with backslashes converted to forward slashes for cross-platform matching

> **`path` at selection time**: a `path` criterion matches when one of its patterns matches a path that actually exists on this machine — one of the configuration's scan folders, `search_dir`, or the working directory. This lets a per-machine config select itself on the machine where its folders exist, even when hostnames are not distinctive.

### Example Per-Machine Configuration

```yaml
configs:
  base:
    match:
      hostname: ["*"]
    scan: "C:/Users/YourName/Workspace"
    extensions: [All, .lnk]
    filters: ["", PROD]
    row_colors:
      - pattern: SPECIFIC
        color: "#FF0000"

  production:
    extends: base
    match:
      hostname: ["WORKSTATION-01", "re:^WORKSTATION-\\d+$"]
      ip: ["192.168.1.100", "10.0.0.*"]
      path: ["/projects/engineering", "re:^/data/.*$"]
    scan:
      - "Z:/Projects/Engineering/station1"
      - "Z:/Projects/Shared"
    extensions: [.pdf, .docx, .lnk, .xlsx]
    filters: [tmp, dev, prod]
    row_colors:
      - pattern: PROD
        color: "#1565C0"
      - pattern: DEV
        color: "#757575"
    search_exclude_files: ["*draft*", "*.bak"]
```

### Multi-Folder Configurations in the Directory Field

The web UI's Directory field lists one entry per scan root, plus a **group entry** for every configuration whose `scan:` list holds more than one folder:

- **Group entry** — displayed as `📁 <name> — N folders` (e.g. `📁 production — 2 folders` for the example above). Selecting it commits the configuration name and scans **all its folders in one merged pass**, with duplicate rows deduplicated across folders.
- **Missing folders** are named, never silent: if some of the folders do not exist, the scan runs on the existing ones and a warning lists the missing ones (`2 of 5 folders do not exist: Z:/gone, ...`). If **none** of the folders exists, the scan is refused with an explicit error (`None of the 5 folders exists: ...`).
- **Watch follows all folders**: enabling watch mode starts one watcher per existing folder of the selection. A folder that disappears degrades the watch with a warning naming it, while the remaining folders keep watching.
- **Individual folders stay selectable**: every folder of a group is also offered as its own 📄 path entry, so a single folder can still be scanned or watched alone.

At startup, a machine matching a multi-folder configuration lands on the group entry.

---

## Search Operators

The **Extension** and **Filter** fields are editable and accept Google-style expressions:

### Syntax

| Operator     | Symbol  | Example              | Description                       |
| ------------ | ------- | -------------------- | --------------------------------- |
| NOT          | `-`     | `Prod -backup`       | Rejects files containing "backup" |
| include      | `+`     | `+Prod`              | Explicit inclusion (= plain)      |
| OR           | `OR`    | `Prod OR Dev`        | Accepts either term               |
| exact phrase | `"..."` | `"V2026.7"`          | Literal substring in quotes       |
| implicit AND | space   | `Production Program` | Both terms must match             |

### Precedence (highest to lowest)

1. Quoted phrases → one literal term
2. `-` or `+` prefix → binds to immediately following term
3. Space (AND) → all terms in a group must match
4. OR → separates alternative groups

### Usage Examples

```
# Files containing "Prod" but not "backup"
Prod -backup

# Files containing "Prod" or "Dev"
Prod OR Dev

# Files containing exactly "V2026.7"
"V2026.7"

# Files containing "Production" AND "Program"
Production Program
```

### Attribute Operators (size, modified, created)

In the **Filter** field (and the web UI filter bar), a token shaped `key:value` with
a known key and a parseable value is evaluated against the file's `stat` snapshot.
Keys are `size`, `size_bytes` (aliases — same bytes), `modified` and `created`;
keys and units are **case-insensitive**. There is deliberately no `path` key: plain
terms already substring-match the display path. The **Extension** field matches
suffixes and has no attribute data, so an attribute-shaped term there is treated as
a literal substring. Quoted phrases (`"size:>10mb"`) are always literal, never
operators.

| Expression               | Meaning                                                                        |
| ------------------------ | ------------------------------------------------------------------------------ |
| `size:>10mb`             | Size strictly greater than 10 MB (binary units, 1 KB = 1024 B)                 |
| `size:<500kb`            | Size strictly less than 500 KB                                                 |
| `size:1048576`           | Size equal to the operand (bare magnitude = equality)                          |
| `size:1kb..1mb`          | Size range — inclusive on both ends                                            |
| `modified:>2026-11-01`   | Modified on or after the local midnight of that date (Nov 1 files match)       |
| `modified:<2026-11-01`   | Modified strictly before that local midnight (the whole day is excluded)       |
| `modified:2026-11-01`    | Modified during that local day (bare date)                                     |
| `modified:today`         | Modified during the local day of evaluation                                    |
| `modified:<7d`           | Modified **within the last 7 days** (recent files)                             |
| `modified:>7d`           | Modified **more than 7 days ago** (older files)                                |
| `modified:1d..7d`        | File age between 1 and 7 days — inclusive                                      |
| `created:…`              | Same grammar as `modified`, applied to the creation time (on Linux: inode-change time) |
| `-size:>10mb`            | Negation — flips the operator's outcome                                        |

> **⚠️ Duration reading (GNU-find style)** — a duration bounds the file's **age**,
> not its timestamp:
>
> - `modified:<7d` = age **less** than 7 days = modified **within the last 7 days** (recent files)
> - `modified:>7d` = age **greater** than 7 days = modified **more than 7 days ago** (old files)

**Operands** — sizes use binary units `b` `kb` `mb` `gb` `tb` (a plain number is
bytes; decimals floored to whole bytes), durations use units `s` `m` `h` `d` `w`
(decimals floored, e.g. `<0.5d` = 12 hours), dates are `YYYY-MM-DD` in local time
(a date denotes its local midnight; `today` anchors to the local midnight of
evaluation). Ranges `a..b` (no spaces) are inclusive at the named granularity;
each side resolves independently by its own kind.

**Fallback and composition** — malformed operators (`size:abc`, `modified:>10mb`,
a bare duration `modified:7d`, a broken range `1..2..3`) are not errors: they fall
back to literal substring matching. Composition follows the Google-style grammar
above (space = AND, `OR`, `-term`, `+term`), and date/duration comparisons read
the clock **at evaluation time**, so `today` and `<7d` stay honest in a long-lived
session. The web UI filter bar implements the identical grammar.

> **Performance** — a filter carrying at least one attribute operator makes each
> scan perform one `stat` per candidate file (executed in the parallel worker
> pool). A scan is fully stat-free only when the filter has no attribute operator
> **and** the `columns:` block has no attribute keyword — see
> [Dynamic Columns](./columns-guide.en.md).

---

## Row Coloring (`row_colors`)

Row coloring allows highlighting files based on their name.

### Syntax

```
row_colors = PATTERN1:#HEX1, PATTERN2:#HEX2, ...
```

- `PATTERN`: Substring to search for in filename (case-insensitive)
- `#HEX`: Hex color code in RRGGBB format

### Priority Rules

1. `defaults` rules are applied first (base)
2. `configs` rules are **appended** after
3. Per-config rules have priority (checked first)

### Example

```yaml
defaults:
  row_colors:
    - pattern: PROD
      color: "#1565C0"
    - pattern: DEV
      color: "#757575"

configs:
  configuration_1:
    row_colors:
      - pattern: SPECIFIC
        color: "#FF0000"
      - pattern: PROD
        color: "#00FF00"
```

In this example:

- Files containing "SPECIFIC" will be red (#FF0000) — priority
- Files containing "PROD" will be green (#00FF00) — priority
- Files containing "DEV" will be gray (#757575) — base

---

## CLI Command Lines

```bash
# Interactive mode (reads .profiles)
python -m profiles

# Explicit configuration file
python -m profiles --config PATH/.profiles

# Headless mode (no GUI)
python -m profiles --headless

# Regenerate starter configuration file
python -m profiles --init
```

The starter content written by `--init` is also available from the web UI: open the configuration editor (**Config** button in the status bar) and click **New** — see [Configuration Editor](#configuration-editor-web-ui).

---

## Configuration Editor (Web UI)

The web UI includes a built-in **YAML configuration editor** — no external editor required.

### Opening the Editor

Click the **Config** button in the status bar (bottom of the window). The editor opens fullscreen with the active configuration file's content.

> The editor header also carries an **Open in OS** button that hands the file to your system's default editor, if you prefer your own tooling.

### Toolbar

| Button       | Action                                                                                                                                              |
| ------------ | --------------------------------------------------------------------------------------------------------------------------------------------------- |
| **New**      | Load the starter configuration template (the same content `--init` writes to disk) into the editor. Unsaved edits are confirmed first.                |
| **Test**     | Validate the editor content in memory; any issues are listed without touching the session or the disk.                                               |
| **Revert**   | Discard edits and reload the file from disk (confirmed first when the editor is dirty).                                                              |
| **Save**     | Write the editor content to the active configuration file on disk. Hidden while the session runs a trial config with no file behind it.               |
| **Save As**  | Write the content to a **new** file (see below) — this also anchors the session to that file.                                                        |
| **Apply**    | Trial the editor content as the **session configuration** — in-memory only, nothing is written to disk.                                               |

Keyboard: `Ctrl/Cmd+S` saves when the file is anchored to disk; otherwise it falls back to **Apply**.

### The Two-Step Model: Apply vs Save

- **Apply** is a *session trial*: the text is parsed and becomes the live configuration immediately (directory, extensions, filters and theme are re-derived), but nothing is written to disk. The trial disappears on restart, and a **Reload** returns to the file on disk.
- **Save** (and **Save As**) *anchor* the text to a file: the file is written and the session switches to it. What you see in the editor is what the next launch will read.

### Compliance Gate (Save & Save As)

Saving runs a validation first. If issues are found, a dialog lists them and blocks the write until you choose:

- **Go back and fix** — returns to the editor with the issues listed above it;
- **Force save anyway** — writes the file despite the issues (the file will load with default values until they are fixed).

### Save As

- Allowed extensions: **`.profiles`** and **`.profiles.yaml`** (case-insensitive).
- If a file with the same name already exists in the chosen directory, a **Replace** confirmation is required before overwriting it.

---

## Advanced Configuration Examples

### Complete Multi-Machine Setup

```yaml
defaults:
  title: Production Launch System
  gui_auto_launch: true
  close_after_execute: false
  theme: dark
  search_dir: /path/to/production/root
  extensions: [All, .lnk, .pdf, .docx, .xlsx]
  filters: ["", PROD, DEV, DEV, TMP]
  row_colors:
    - pattern: PROD
      color: "#1565C0"
    - pattern: DEV
      color: "#757575"
    - pattern: TMP
      color: "#BAC015"
    - pattern: TEST
      color: "#FF6F00"
  search_exclude_dirs: [.git, tmp, Obsolete, Debug, Backup]

# Dynamic columns — a TOP-LEVEL `columns:` mapping, NOT a `defaults:` key
# (the defaults block ignores unknown keys, so `columns:`/`column_widths:`
# placed there would silently do nothing).
columns:
  File:
    name: File
    width: 500
    stretch: true
    match: ".*"
  Version:
    match: "[-_]V(\\d+(?:\\.\\d+)*)"
    width: 120
  Classification:
    match: type
    width: 150
  Date:
    match: date
    width: 100

configs:
  configuration_1:
    match:
      hostname: ["WORKSTATION-PROD-01"]
    scan: /path/to/production/station1
    extensions: [.lnk, .pdf]
    filters: ["", prod, specific]
    row_colors:
      - pattern: CRITICAL
        color: "#B71C1C"
      - pattern: PROD
        color: "#0D47A1"

  configuration_2:
    match:
      hostname: ["WORKSTATION-ENG-05"]
    scan: /path/to/engineering/tests
    extensions: [.lnk, .txt, .log]
    filters: ["", dev, test, debug]
    row_colors:
      - pattern: DEV
        color: "#4A148C"
      - pattern: TEST
        color: "#E65100"
      - pattern: DEBUG
        color: "#006064"

  configuration_3:
    match:
      hostname: ["*"]
    scan: /path/to/production
    extensions: [.lnk]
    filters: ["", PROD]
    row_colors: []
```

### Minimal Production Setup

```yaml
defaults:
  theme: dark
  row_colors:
    - pattern: PROD
      color: "#1565C0"

configs:
  configuration_1:
    match:
      hostname: ["*"]
    scan: /path/to/production
    extensions: [.lnk]
```

### Development Environment with Color Coding

```yaml
defaults:
  theme: light
  row_colors:
    - pattern: DEV
      color: "#757575"
    - pattern: TEST
      color: "#FF6F00"
    - pattern: TMP
      color: "#BAC015"

configs:
  configuration_1:
    match:
      hostname: ["*"]
    scan: /path/to/development/project
    extensions: [.lnk, .py, .sh]
    filters: ["", dev, test, tmp]
    row_colors:
      - pattern: FEATURE
        color: "#2E7D32"
      - pattern: BUG
        color: "#C62828"
      - pattern: REFACTOR
        color: "#6A1B9A"
```

---

## Search Operator Deep Dive

### Complex Search Expressions

```yaml
# Find production files, exclude backups, include specific version
  extensions: [.lnk]
  filters: ["Prod -backup +V2026.7"]

# Multiple alternatives with exact phrases
  filters: ['"Production Program" OR "Test Suite" -deprecated']

# Combine AND and OR logic
  filters: ['(Prod OR Dev) -tmp "V2026.*"']
```

### Operator Precedence Examples

| Expression     | Meaning             | Matches                                                   |
| -------------- | ------------------- | --------------------------------------------------------- |
| `Prod -backup` | Prod AND NOT backup | `prod_file.lnk` ✅, `prod_backup.lnk` ❌                  |
| `Prod OR Dev`  | Prod OR Dev         | `prod_file.lnk` ✅, `dev_file.lnk` ✅, `test_file.lnk` ❌ |
| `"V2026.7"`    | Exact phrase        | `file_V2026.7.lnk` ✅, `V2026.7_test.lnk` ✅              |
| `Prod Program` | Prod AND Program    | `prod_program.lnk` ✅, `prod_file.lnk` ❌                 |

---

## Row Coloring Best Practices

### Color Palette Recommendations

| Category        | Hex Code          | Use Case            | Example Pattern      |
| --------------- | ----------------- | ------------------- | -------------------- |
| **Production**  | `#1565C0` (Blue)  | Production files    | `PROD`, `PROD_`      |
| **Development** | `#757575` (Gray)  | Development files   | `DEV`, `DEV_`        |
| **Testing**     | `#FF6F00` (Amber) | Test files          | `TEST`, `TEST_`      |
| **Temporary**   | `#BAC015` (Olive) | Temporary files     | `TMP`, `TEMP`        |
| **Critical**    | `#B71C1C` (Red)   | Critical production | `CRITICAL`, `URGENT` |
| **Feature**     | `#2E7D32` (Green) | Feature branches    | `FEATURE`, `FEAT`    |
| **Bug Fix**     | `#C62828` (Red)   | Bug fixes           | `BUG`, `FIX`         |

### Priority Resolution Example

```yaml
defaults:
  row_colors:
    - pattern: PROD
      color: "#1565C0"
    - pattern: DEV
      color: "#757575"

configs:
  configuration_1:
    row_colors:
      - pattern: PROD
        color: "#0D47A1"
      - pattern: SPECIFIC
        color: "#FF0000"
```

**Resolution order for file `PROD_test.lnk`:**

1. Check `configs` rules first → `PROD:#0D47A1` (darker blue) ✅
2. If no match, check `defaults` rules → `PROD:#1565C0` (standard blue)
3. Final: `SPECIFIC:#FF0000` (red) for files containing "SPECIFIC"

---

## Troubleshooting

### Issue: Configuration not applied

**Symptoms**: GUI shows default values instead of configured values.

**Diagnosis**:

1. Verify file location: `.profiles` must be in CWD or parent directories
2. Check file name: Must be exactly `.profiles` (hidden file on Unix)
3. Use explicit path: `python -m profiles --config /path/to/.profiles`

**Solution**:

```bash
# Check if file exists
ls -la .profiles          # Linux/macOS
dir .profiles            # Windows

# Use explicit configuration
python -m profiles --config C:\path\to\.profiles
```

### Issue: Colors not applied correctly

**Symptoms**: Files appear with default colors instead of configured colors.

**Diagnosis**:

1. Check hex format: Must be `#RRGGBB` (7 characters including #)
2. Verify pattern matching: Pattern is case-insensitive substring match
3. Check priority: Per-config rules override global rules

**Solution**:

```yaml
# ✅ CORRECT format
  row_colors:
    - pattern: PROD
      color: "#1565C0"
    - pattern: DEV
      color: "#757575"

# ❌ WRONG formats (will be ignored)
  row_colors:
    - pattern: PROD
      color: "#1565C"
    - pattern: DEV
      color: "#75757  # Too short"
  row_colors:
    - pattern: PROD
      color: "1565C0"
    - pattern: DEV
      color: "757575  # Missing #"
  row_colors:
```

### Issue: Extensions not matching

**Symptoms**: Files with expected extensions don't appear in results.

**Diagnosis**:

1. Extension field matches **full suffix** (no leading dot required)
2. Comparison is case-insensitive
3. "All" option shows all file types

**Solution**:

```yaml
# Match .lnk files (both .lnk and .LNK — all equivalent)
  extensions: [All, .lnk, .LNK]

# Match multiple extensions
  extensions: [All, .lnk, .pdf, .docx, .xlsx]

# To match ALL files regardless of extension
  extensions: [All]
```

### Issue: Recursive search too slow

**Symptoms**: Scanning takes a long time on large directory trees.

**Solution**:

```yaml
defaults:
# Exclude common large directories
  search_exclude_dirs: [.git, node_modules, __pycache__, bin, obj, Debug, Release, tmp]

# Or scan the selected directory only for the initial scan (Depth 1)
  max_search_depth: 1
```

---

## Performance Tips

### Optimize Scan Speed

1. **Exclude unnecessary directories**:

   ```yaml
  search_exclude_dirs: [.git, node_modules, __pycache__, bin, obj]
```

2. **Limit file extensions**:

```yaml
  extensions: [.lnk, .pdf]  # Only scan these types
```

3. **Use specific search directory**:
```yaml
  search_dir: /path/to/production/specific_folder  # Narrower scope
```

### Memory Optimization

For very large directories (>10,000 files):

- Start with a shallow depth (Depth 1 — selected directory only)
- Use filter patterns to narrow results
- Consider splitting into multiple configuration sections

---

## FAQ

**Q: Can I have multiple `.profiles` files?**  
A: Yes, but only the first one found (from CWD upward) is used. Use `--config` for explicit selection.

**Q: How do I test a configuration without launching?**  
A: Use `--headless` mode: `python -m profiles --headless --config path/.profiles`

**Q: Can I use environment variables?**  
A: Not currently supported. Use absolute paths or configure per-machine sections.

**Q: What happens if two sections match?**  
A: The first matching section (by order in the `configs` dictionary) is used. The catch-all (`match.hostname: ["*"]`) should be last.

**Q: How do I reset to defaults?**  
A: Delete `.profiles` or run `python -m profiles --init` to regenerate. The same starter template can also be loaded into the web UI editor with **New**.

---

## Changelog

### Version 1.0 (Current)

- Full YAML-format configuration support
- Per-machine `configs` sections
- Row coloring with pattern matching
- Advanced search operators (-, +, OR, quotes)
- CLI flags for explicit configuration

### Planned Features

- Environment variable substitution
- Configuration validation tool
- Configuration import/export
