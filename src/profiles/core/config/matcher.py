"""Machine-configuration matching — match criteria evaluation.

Single Responsibility: match a :class:`MachineConfiguration`'s criteria
(hostname, IP, path) against the current environment using either
``fnmatch`` globs or ``re:``-prefixed regex, with cross-platform path
normalization. No I/O, no UI dependencies. Pure stdlib.
"""

import fnmatch
import os
import re
from collections.abc import Sequence

from profiles.core.config.models import AppConfig, MachineConfiguration


def _normalize_path(path: str) -> str:
    """Normalize filesystem path for cross-platform matching."""
    if not path:
        return ""
    expanded = os.path.expanduser(path)
    norm = os.path.normpath(expanded)
    return norm.replace("\\", "/").lower()


def match_pattern(pattern: str, value: str, is_path: bool = False) -> bool:
    """Match value against pattern (glob or regex)."""
    if not pattern or not value:
        return False

    if pattern.startswith("re:"):
        regex = pattern[3:]
        target = _normalize_path(value) if is_path else value
        try:
            return bool(re.search(regex, target, re.IGNORECASE))
        except re.error:
            return False

    if is_path:
        norm_pattern = _normalize_path(pattern)
        norm_value = _normalize_path(value)
        return fnmatch.fnmatch(norm_value, norm_pattern)

    return fnmatch.fnmatch(value.lower(), pattern.lower())


def eval_criteria_list(patterns: Sequence[str], candidate: str, is_path: bool = False) -> bool:
    """Return True if any pattern in patterns matches candidate."""
    return any(match_pattern(pat, candidate, is_path=is_path) for pat in patterns)


def matches_machine_config(
    config: MachineConfiguration,
    hostname: str,
    ip: str = "",
    paths: Sequence[str] = (),
) -> bool:
    """Evaluate if machine config matches current environment (OR logic).

    Args:
        config: Machine configuration whose ``match`` criteria to evaluate.
        hostname: Hostname candidate (empty = hostname criteria cannot match).
        ip: IP candidate (empty = IP criteria cannot match).
        paths: Path candidates — ``match.path`` patterns match when any of
            them matches any candidate (empty = path criteria cannot match).
    """
    m = config.match
    if m.hostname and eval_criteria_list(m.hostname, hostname):
        return True
    if m.ip and eval_criteria_list(m.ip, ip):
        return True
    return bool(m.path) and any(
        eval_criteria_list(m.path, candidate, is_path=True) for candidate in paths
    )


def select_active_configuration(
    config: AppConfig,
    hostname: str,
    ip: str = "",
    paths: Sequence[str] = (),
) -> MachineConfiguration | None:
    """Select the first matching configuration or default fallback.

    Pure: candidates are supplied by the caller —
    :mod:`profiles.core.config.service` auto-detects the local IP and the
    existing scan/cwd paths before calling this.
    """
    for machine in config.configurations:
        if matches_machine_config(machine, hostname, ip, paths):
            return machine

    return config.configurations[0] if config.configurations else None
