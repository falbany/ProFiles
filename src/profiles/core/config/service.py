"""Configuration domain operations.

Single Responsibility: pure operations over :class:`AppConfig` — merging
per-host overrides, auto-selecting directories, hostname matching. No
config-file I/O, no UI dependencies.

Extracted from ``profiles.gui.main_window`` so that config merging,
directory auto-selection, and other domain logic can be reused by CLI
and future TUI front-ends without importing Tkinter.

Auto-selection candidates (issue #120): the ``match.ip`` and ``match.path``
criteria are evaluated against the local IP (probed lazily, only when some
configuration declares ``match.ip``) and the existing scan roots /
``search_dir`` / working directory (probed only when some configuration
declares ``match.path``).
"""

from __future__ import annotations

import logging
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from profiles.core.config.matcher import matches_machine_config, select_active_configuration
from profiles.core.config.models import AppConfig, MachineConfiguration
from profiles.utils.network import get_local_ip

_LOGGER = logging.getLogger(__name__)


@dataclass(frozen=True)
class DirectoryEntry:
    """A single entry in the directory combobox.

    Attributes:
        label: Display text (config name or path).
        icon: Visual prefix — ``"📁"`` for a config group, ``"📄"`` for a
            single path.
        paths: Filesystem paths to scan when this entry is selected.
    """

    label: str
    icon: str
    paths: list[str]


def _ip_candidate(config: AppConfig) -> str:
    """Return the local IP when some configuration declares ``match.ip``.

    Probing the network stack can block for up to a second on offline
    machines, so it is skipped entirely until an ``ip`` criterion exists
    to consume it (issue #120).
    """
    if not any(cfg.match.ip for cfg in config.configurations):
        return ""
    ip = get_local_ip()
    _LOGGER.debug("match.ip criteria present — probed local IP: %s", ip)
    return ip


def _path_candidates(config: AppConfig) -> list[str]:
    """Return the existing paths ``match.path`` patterns are matched against.

    The candidate set is the configured scan roots (all configurations plus
    ``search_dir``) and the working directory, filtered to paths that
    actually exist — a ``path`` pattern documents a path that must exist on
    this machine (issue #120). Stat'ing is skipped entirely until a
    ``path`` criterion exists to consume it.
    """
    if not any(cfg.match.path for cfg in config.configurations):
        return []
    declared: list[str] = []
    if config.search_dir:
        declared.append(config.search_dir)
    for cfg in config.configurations:
        declared.extend(p for p in cfg.scan if p)
    declared.append(str(Path.cwd()))
    candidates = [candidate for candidate in declared if _path_exists(candidate)]
    _LOGGER.debug(
        "match.path criteria present — existing path candidates: %s",
        candidates,
    )
    return candidates


def _path_exists(candidate: str) -> bool:
    """Existence check tolerant of hostile path strings (NUL bytes, …)."""
    try:
        return Path(candidate).expanduser().exists()
    except (OSError, ValueError):
        return False


def find_active_config(
    config: AppConfig,
    directory: str,
) -> MachineConfiguration | None:
    """Return the ``MachineConfiguration`` matching *directory*.

    *directory* may be either a config display name (from the combobox)
    or a filesystem path. When it is a config name, the config with that
    name is returned directly. When it is a path, the config whose
    ``scan`` list contains that path is returned.

    Returns ``None`` when no match is found.
    """
    if not directory:
        return None

    # Try matching by config name first (case-insensitive)
    for cfg in config.configurations:
        if cfg.name and cfg.name.lower() == directory.lower():
            return cfg

    # Fall back to path-based matching
    selected_dir_normalized = str(Path(directory).resolve())

    for cfg in config.configurations:
        if any(
            str(Path(scan_dir).resolve()).casefold() == selected_dir_normalized.casefold()
            for scan_dir in cfg.scan
        ):
            return cfg

    for cfg in config.configurations:
        if matches_machine_config(cfg, "", "", (selected_dir_normalized,)):
            return cfg
    return None


def find_config_by_name(
    config: AppConfig,
    name: str,
) -> MachineConfiguration | None:
    """Return the first ``MachineConfiguration`` whose ``name`` matches.

    Matching is case-insensitive. Returns ``None`` when no config has
    the given name.
    """
    if not name:
        return None
    for cfg in config.configurations:
        if cfg.name and cfg.name.lower() == name.lower():
            return cfg
    return None


def find_configuration_by_hostname(
    config: AppConfig,
    hostname: str,
) -> MachineConfiguration | None:
    """Find the machine configuration matching *hostname*, IP, or path using MatchCriteria.

    The IP candidate is the probed local address and the path candidates
    are the existing scan roots / ``search_dir`` / working directory
    (:func:`_ip_candidate`, :func:`_path_candidates`) — both probed only
    when the configuration declares the corresponding criteria.

    Args:
        config: Application configuration to search.
        hostname: Hostname to match.

    Returns:
        The matching :class:`MachineConfiguration`, or the first configuration
        when no exact match is found, or ``None`` when the configuration list
        is empty.
    """
    return select_active_configuration(
        config, hostname, _ip_candidate(config), _path_candidates(config)
    )


def _merge_unique(
    active_items: Sequence[str],
    default_items: Sequence[str],
) -> list[str]:
    """Merge *active_items* (per-config) with *default_items* (global defaults).

    Per-config items come first, followed by default items that are not
    already present.  Uses ``dict.fromkeys`` for O(1) dedup while
    preserving insertion order.
    """
    merged: dict[str, None] = dict.fromkeys(active_items)
    merged.update(dict.fromkeys(default_items))
    return list(merged)


def merge_config_overrides(
    config: AppConfig,
    directory: str,
) -> tuple[list[str], list[str]]:
    """Merge per-config extensions/filters with global defaults.

    Returns ``(merged_extensions, merged_filters)``.
    """
    active = find_active_config(config, directory)

    merged_extensions = (
        _merge_unique(active.extensions, config.extensions)
        if active and active.extensions
        else list(config.extensions)
    )

    merged_filters = (
        _merge_unique(active.filters, config.filters)
        if active and active.filters
        else list(config.filters)
    )

    return merged_extensions, merged_filters


def auto_select_directory(config: AppConfig, hostname: str) -> str:
    """Return the best initial combobox selection for *hostname*.

    Priority:
    1. Configuration whose ``match`` criteria matches *hostname* — a
       multi-folder configuration (more than one non-empty ``scan`` path)
       selects its display name (the 📁 group entry); a single-folder
       configuration selects its scan path directly.
    2. First configuration with non-empty ``scan`` paths — same rule.
    3. ``config.search_dir`` (may be empty).

    The returned string is the *committed selection value*: a config name
    for multi-folder groups, a path otherwise — :func:`resolve_selection`
    resolves it back to scan roots.
    """
    active_cfg = select_active_configuration(
        config, hostname, _ip_candidate(config), _path_candidates(config)
    )

    if active_cfg:
        if active_cfg.scan:
            paths = [p for p in active_cfg.scan if p]
            if len(paths) > 1:
                return active_cfg.name or paths[0]
            return paths[0] if paths else (active_cfg.name or "")
        if active_cfg.name:
            return active_cfg.name

    for cfg in config.configurations:
        if cfg.scan:
            paths = [p for p in cfg.scan if p]
            if len(paths) > 1:
                return cfg.name or paths[0]
            return paths[0] if paths else (cfg.name or "")

    return config.search_dir


def choose_active_directory(config: AppConfig, hostname: str) -> Path | None:
    """Return the directory a launch with *config* would activate.

    Single source of truth shared by desktop launch resolution and the
    server's config load/drop endpoints, so loading a configuration at
    runtime behaves exactly like launching with it.

    Priority:
    1. ``config.search_dir`` when it exists on disk;
    2. the hostname-matched machine configuration's first existing scan
       dir (:func:`select_active_configuration` falls back to the first
       configuration when nothing matches, like at launch);
    3. the first existing scan dir of any configuration.

    Returns ``None`` when no candidate exists on disk — callers decide the
    final fallback (keep the current directory, the config file's folder,
    ``Path.cwd()``, …).
    """
    candidates: list[str] = []
    if config.search_dir:
        candidates.append(config.search_dir)
    active_cfg = select_active_configuration(
        config, hostname, _ip_candidate(config), _path_candidates(config)
    )
    if active_cfg:
        candidates.extend(active_cfg.scan)
    for cfg in config.configurations:
        candidates.extend(cfg.scan)

    for candidate in candidates:
        if candidate:
            path = Path(candidate).expanduser()
            if path.exists():
                return path
    return None


def get_unique_directories(config: AppConfig) -> list[str]:
    """Return the list of unique directories from all combined configurations.

    Order is preserved (first occurrence wins).
    """
    seen: set[str] = set()
    result: list[str] = []

    # Check default search dir
    if config.search_dir and config.search_dir not in seen:
        seen.add(config.search_dir)
        result.append(config.search_dir)

    for cfg in config.configurations:
        for scan_dir in cfg.scan:
            if scan_dir and scan_dir not in seen:
                seen.add(scan_dir)
                result.append(scan_dir)
    return result


def get_directory_combobox_values(config: AppConfig) -> list[DirectoryEntry]:
    """Build the list of entries for the directory combobox.

    Each entry is either a config group (📁, scans all its ``scan`` paths)
    or an individual path (📄, scans just that path).

    Order:
    1. ``search_dir`` (if set) as a 📄 path entry.
    2. Each **multi-folder** config's display name (more than one non-empty
       ``scan`` path) as a 📁 entry with all its non-empty ``scan`` paths.
    3. Individual scan paths from all configs as 📄 entries.

    Group entries are emitted only for multi-folder configs: a single-folder
    config contributes just its 📄 path entry (step 3), so a one-directory
    config never shows a redundant duplicate group.

    Paths of multi-folder configs appear both as part of their config group
    (📁) **and** as their own individual entry (📄).  This lets users scan
    an entire config group or pick a single path from it.

    Config groups always include their complete ``scan`` list, even if
    some paths also appear in ``search_dir`` — the scan merges results
    from all paths with deduplication by resolved path.

    Returns:
        List of :class:`DirectoryEntry` objects.
    """
    entries: list[DirectoryEntry] = []
    covered_paths: set[str] = set()

    # 1. Default search_dir as a single-path entry
    if config.search_dir:
        covered_paths.add(config.search_dir)
        entries.append(
            DirectoryEntry(
                label=config.search_dir,
                icon="📄",
                paths=[config.search_dir],
            )
        )

    # 2. Config groups — only for multi-folder configs (more than one
    #    non-empty scan path); single-folder configs are covered by step 3.
    for cfg in config.configurations:
        if not cfg.scan:
            continue
        display_name = cfg.name or ""
        if not display_name:
            continue
        paths = [p for p in cfg.scan if p]
        if len(paths) <= 1:
            continue
        entries.append(
            DirectoryEntry(
                label=display_name,
                icon="📁",
                paths=paths,
            )
        )
        # Don't mark these paths as covered — they should also appear
        # as individual 📄 entries so users can scan a single path
        # from the group without removing the config from their .profiles

    # 3. Remaining individual scan paths (including those owned by configs)
    for cfg in config.configurations:
        for scan_dir in cfg.scan:
            if scan_dir and scan_dir not in covered_paths:
                covered_paths.add(scan_dir)
                entries.append(
                    DirectoryEntry(
                        label=scan_dir,
                        icon="📄",
                        paths=[scan_dir],
                    )
                )

    return entries


@dataclass(frozen=True)
class SelectionResolution:
    """Resolution of a committed Directory-field value (#255).

    Attributes:
        value: The committed string (config name or path), as typed/selected.
        roots: Every scan root the selection covers (may include
            non-existent paths).
        primary: First EXISTING root (filesystem consumers use this);
            ``None`` when none exists.
        config_name: The config's name when this is a group selection,
            else ``None``.
    """

    value: str
    roots: tuple[str, ...]
    primary: str | None
    config_name: str | None


def resolve_selection(config: AppConfig, value: str) -> SelectionResolution | None:
    """Resolve a directory-field value to scan roots.

    Name match (case-insensitive, via :func:`find_config_by_name`) with
    more than one non-empty scan path → group: ``roots`` = all of them and
    ``config_name`` = the config's name. Name match with exactly one
    non-empty scan path → that path (``config_name`` is ``None`` — it
    behaves as a plain folder). Name match with zero scan paths → ``None``
    (caller falls through to path handling). No name match → single path
    (``primary`` = the path when it is an existing directory, else
    ``None``). Empty value → ``None``. Never raises.

    Pure core logic: no path normalization — callers normalize first.
    """
    if not value:
        return None

    matched = find_config_by_name(config, value)
    if matched is not None:
        paths = tuple(p for p in matched.scan if p)
        if not paths:
            return None
        primary = next((p for p in paths if Path(p).expanduser().is_dir()), None)
        return SelectionResolution(
            value=value,
            roots=paths,
            primary=primary,
            config_name=matched.name if len(paths) > 1 else None,
        )

    # No name match: treat the value as a single path.
    primary = value if Path(value).expanduser().is_dir() else None
    return SelectionResolution(value=value, roots=(value,), primary=primary, config_name=None)


def resolve_commit_pair(config: AppConfig, value: str) -> tuple[str | None, Path | None]:
    """Resolve a committed selection value to the (name, path) pair to commit (#255).

    The shared commit policy for every site that turns a committed
    Directory value into runtime state — the server's startup block
    (``routes/config.py``), the desktop launcher mirror
    (``desktop/lifecycle.py``) and the scan route (``routes/scan.py``):
    a config-name match with more than one non-empty ``scan`` path is a
    GROUP, and the group commits its display NAME as the selection echo
    while filesystem consumers anchor on the group's primary (first
    EXISTING) scan root. Anything else commits no name, and the primary
    is the value itself when it is an existing directory.

    Returns:
        ``(group_name, primary)`` — ``group_name`` is the config's display
        name for a group selection (else ``None``); ``primary`` is the
        first existing scan root as a :class:`~pathlib.Path` (else
        ``None``). Callers decide their own fallbacks for a missing
        primary (value-as-path, existing-directory chain, policy default).
        Pure: no path normalization, never raises.
    """
    resolution = resolve_selection(config, value)
    if resolution is None:
        return None, None
    group_name = resolution.config_name or None
    primary = Path(resolution.primary) if resolution.primary else None
    return group_name, primary


__all__ = [
    "DirectoryEntry",
    "SelectionResolution",
    "auto_select_directory",
    "choose_active_directory",
    "find_active_config",
    "find_config_by_name",
    "find_configuration_by_hostname",
    "get_directory_combobox_values",
    "get_unique_directories",
    "merge_config_overrides",
    "resolve_commit_pair",
    "resolve_selection",
]
