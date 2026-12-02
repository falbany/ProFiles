"""Column extraction rules for ProFiles.

Provides dynamic column configuration via regex patterns extracted from
filenames. Supports custom columns beyond the default File and Version.

Usage:
    from profiles.core.processing.column_extractor import ColumnExtractor, ColumnRule

    extractor = ColumnExtractor()
    extractor.add_rule("Device", r"Device_(\\w+)")
    extractor.add_rule("Version", r"_V(.+)", priority=10)

    filename = "PROD_Device_ABC123_V1.0.2-beta.mttl"
    values = extractor.extract_all(filename)
    # {"File": "PROD_Device_ABC123_V1.0.2-beta.mttl", "Device": "ABC123", "Version": "1.0.2-beta"}
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass
from datetime import datetime
from functools import lru_cache
from pathlib import Path
from typing import ClassVar

from profiles.core.processing.file_metadata import FileAttrs
from profiles.core.telemetry import events

_logger = logging.getLogger("profiles")


BUILTIN_PATTERNS: dict[str, str] = {
    "version": r"[-_]V(\d+(?:\.\d+)*)(?=[^\\/]*\.[a-zA-Z0-9]+$)",
    "date": r"(\d{4}[-_]\d{2}[-_]\d{2}|\d{8})",
    "git_commit": r"_g([a-f0-9]{7})",
    "type": r"(PRO|ENG|DEV|TMP|DEBUG)(?!.*(?:PRO|ENG|DEV|TMP|DEBUG))",
    "filename": r"([^/\\]+)$",
    "extension": r"\.([^./\\]+)$",
}

# Attribute keywords are NOT regexes: they resolve from a FileAttrs stat
# snapshot and must short-circuit before the compiled() regex machinery.
ATTRIBUTE_KEYWORDS: set[str] = {"size", "size_bytes", "modified", "created"}

# strftime pattern used by "modified"/"created" when no transform is set
# (rendered in local time).
DEFAULT_ATTR_DATETIME_FORMAT = "%Y-%m-%d %H:%M:%S"

# The `path` keyword resolves the containing directory of the display path
# (string-derived, never stats).  Kept separate from ATTRIBUTE_KEYWORDS.
_PATH_KEYWORD = "path"


@lru_cache(maxsize=256)
def _translate_transform(transform: str) -> str:
    """Translate ``{group:N}`` to ``\\g<N>`` once per distinct transform string.

    The ``{group:N}`` user-friendly syntax is a pure function of the transform
    text, so the translation is memoized (#296): a column with a fixed
    transform pays the ``re.sub`` once, not once per file. Cleared via
    :meth:`ColumnRule.clear_cache` for test isolation.
    """
    return re.sub(r"\{group:(\d+)\}", lambda m: r"\g<" + m.group(1) + ">", transform)


def format_human_size(n: int) -> str:
    """Format a byte count in human-readable binary units (1 KB = 1024 B).

    Args:
        n: Size in bytes.

    Returns:
        A string like ``"512 B"``, ``"1.5 MB"`` or ``"1 MB"`` — one decimal
        place, with a trailing ``".0"`` stripped.

    Examples:
        >>> format_human_size(0)
        '0 B'
        >>> format_human_size(1572864)
        '1.5 MB'
    """
    if n < 1024:
        return f"{n} B"
    value = float(n)
    unit = "TB"
    for candidate in ("KB", "MB", "GB", "TB"):
        value /= 1024
        if value < 1024:
            unit = candidate
            break
    formatted = f"{value:.1f}".rstrip("0").rstrip(".")
    return f"{formatted} {unit}"


@dataclass
class ColumnRule:
    """A single column extraction rule.

    Attributes:
        name: Column header name (must match config column_names).
        match: Built-in keyword (e.g. "version") or raw regex pattern.
        transform: Optional replacement pattern with group backreferences
            (e.g. "\\1 (Build \\2)"). If omitted, group 1 is returned when it
            exists, else the whole match (group 0).
        priority: Extraction priority (higher = processed first).
        default: Default value if pattern doesn't match.
        group: Legacy explicit group index (0 = entire match, 1+ = captured
            group). Only consulted when ``transform`` is not set and ``group``
            differs from the default of 1.
    """

    name: str
    match: str
    transform: str | None = None
    priority: int = 0
    default: str = ""
    group: int = 1

    # Class-level cache for compiled patterns shared across all instances.
    # This avoids recompiling the same pattern repeatedly.  Cleared via
    # :meth:`clear_cache` to support test isolation.
    _compiled: ClassVar[dict[str, re.Pattern]] = {}
    _warned: ClassVar[set[str]] = set()  # patterns already logged as invalid
    _BROKEN_SENTINEL: ClassVar[re.Pattern] = re.compile(r"(?!)")  # never-matching placeholder

    @classmethod
    def clear_cache(cls) -> None:
        """Clear the compiled-pattern cache and warning set.

        Useful in test teardown to prevent state leakage between tests
        that use malformed regex patterns.
        """
        cls._compiled.clear()
        cls._warned.clear()
        _translate_transform.cache_clear()

    def _resolve_pattern(self) -> str:
        """Return the built-in pattern for a keyword, else the raw regex."""
        pattern_key = self.match.lower()
        if pattern_key in BUILTIN_PATTERNS:
            return BUILTIN_PATTERNS[pattern_key]
        return self.match

    @property
    def is_attribute(self) -> bool:
        """True when this rule's match is an attribute keyword.

        Attribute keywords (``size``, ``size_bytes``, ``modified``,
        ``created``) are case-insensitive and resolve from a
        :class:`~profiles.core.processing.file_metadata.FileAttrs` snapshot
        instead of the filename regex.
        """
        return self.match.lower() in ATTRIBUTE_KEYWORDS

    def compiled(self) -> re.Pattern:
        """Get compiled regex pattern with caching.

        Invalid patterns fall back to a never-matching sentinel after
        logging a warning once.  This keeps the GUI/caller alive on
        malformed ``[COLUMN_*]`` expressions instead of crashing the
        whole scan.
        """
        pattern = self._resolve_pattern()
        if pattern not in ColumnRule._compiled:
            try:
                ColumnRule._compiled[pattern] = re.compile(pattern, re.IGNORECASE)
            except re.error as exc:
                if pattern not in ColumnRule._warned:
                    events.degraded(
                        _logger,
                        component="columns",
                        operation="extraction",
                        error=(
                            f"invalid regex for column {self.name!r} ({pattern}): "
                            f"{exc} -- using default value as fallback"
                        ),
                    )
                    ColumnRule._warned.add(pattern)
                ColumnRule._compiled[pattern] = ColumnRule._BROKEN_SENTINEL
        return ColumnRule._compiled[pattern]

    def extract(self, filename: str, translated_transform: str | None = None) -> str:
        """Extract value from filename using match and transform.

        If ``transform`` is set, uses Python's ``match.expand()`` with group
        backreferences. The ``{group:N}`` syntax is supported as a
        user-friendly alternative to ``\\g<N>`` — it is translated to
        ``\\g<N>`` before calling ``expand()``. Otherwise, if the legacy
        ``group`` index differs from 1, returns that explicit group
        (0 = full match). Otherwise returns group 1 if it exists, else
        the whole match (group 0).

        Args:
            filename: The filename to extract value from.
            translated_transform: The ``{group:N}`` → ``\\g<N>`` translation
                of ``self.transform``, pre-computed by the caller (the
                extractor's dispatch snapshot) so the per-file path skips the
                ``re.sub`` (#296). ``None`` translates on demand via the
                memoized :func:`_translate_transform`.

        Returns:
            Extracted value or default if no match / group is missing.
        """
        match = self.compiled().search(filename)
        if not match:
            return self.default

        try:
            if self.transform:
                # Translate {group:N} syntax to \g<N> for re.Pattern.expand()
                transform = (
                    translated_transform
                    if translated_transform is not None
                    else _translate_transform(self.transform)
                )
                return match.expand(transform)
            if self.group != 1:
                return match.group(0) if self.group == 0 else match.group(self.group)
            return match.group(1) if match.lastindex and match.lastindex >= 1 else match.group(0)
        except (IndexError, AttributeError, re.error):
            return self.default

    def extract_attr(self, attrs: FileAttrs | None) -> str:
        """Return the display value of an attribute rule from a stat snapshot.

        Dispatches on the rule's keyword: ``size`` renders a human-readable
        size, ``size_bytes`` the raw byte count, ``modified`` the mtime and
        ``created`` the birthtime — both formatted with ``transform`` as a
        strftime pattern, else
        :data:`DEFAULT_ATTR_DATETIME_FORMAT` (local time).

        Args:
            attrs: Stat snapshot for the file, or ``None`` when unavailable.

        Returns:
            The formatted attribute value, the rule ``default`` when ``attrs``
            is ``None`` (or the rule carries no recognized keyword).
        """
        if attrs is None:
            return self.default
        key = self.match.lower()
        if key == "size":
            return format_human_size(attrs.size_bytes)
        if key == "size_bytes":
            return str(int(attrs.size_bytes))
        if key in ("modified", "created"):
            pattern = self.transform or DEFAULT_ATTR_DATETIME_FORMAT
            timestamp = attrs.mtime if key == "modified" else attrs.birthtime
            return datetime.fromtimestamp(timestamp).strftime(pattern)
        return self.default


class ColumnExtractor:
    """Extracts column values from filenames using configurable rules.

    The extractor keeps an **immutable snapshot** of its rules (a tuple
    always sorted by priority).  Mutations rebuild the tuple in a single
    atomic assignment; extraction only ever reads it.  Once built, the
    extractor can therefore be shared safely across worker threads.

    Example:
        extractor = ColumnExtractor()
        extractor.add_rule("File", r"(.+)", group=0, priority=100)
        extractor.add_rule("Version", r"_V([^_]+)", priority=10)
        extractor.add_rule("Device", r"Device_([A-Z0-9]+)", priority=5)

        values = extractor.extract_all("PROD_Device_ABC123_V01.mttl")
        # {"File": "PROD_Device_ABC123_V01.mttl", "Version": "01", "Device": "ABC123"}
    """

    def __init__(self) -> None:
        """Initialize the column extractor with no rules."""
        self._rules: tuple[ColumnRule, ...] = ()
        self._dispatch: dict[str, tuple[str, ColumnRule, str | None]] = {}
        self._attribute_names: frozenset[str] = frozenset()
        self._rebuild_dispatch()

    def _rebuild_dispatch(self) -> None:
        """Rebuild the dispatch snapshot atomically from ``self._rules`` (#296).

        The name → (kind, rule, translated) table and the attribute-name set
        are derived once per mutation instead of per file. Both are replaced
        as complete snapshots; a concurrent reader sees either the old or the
        new pair, never a partial one (the extractor is built before the
        worker pool starts, so the normal scan path is read-only). *kind* is
        ``"attribute"``, ``"path"`` or ``"regex"``; *translated* is the
        pre-translated ``{group:N}`` transform for regex rules (``None`` when
        the rule has no transform or does not use one).
        """
        dispatch: dict[str, tuple[str, ColumnRule, str | None]] = {}
        attribute_names: set[str] = set()
        for rule in self._rules:
            if rule.is_attribute:
                kind = "attribute"
                translated = None
                attribute_names.add(rule.name)
            elif rule.match.lower() == _PATH_KEYWORD:
                kind = "path"
                translated = None
            else:
                kind = "regex"
                translated = _translate_transform(rule.transform) if rule.transform else None
            dispatch[rule.name] = (kind, rule, translated)
        self._dispatch = dispatch
        self._attribute_names = frozenset(attribute_names)

    def add_rule(
        self,
        name: str,
        match: str,
        transform: str | None = None,
        priority: int = 0,
        default: str = "",
        group: int = 1,
    ) -> None:
        """Add a column extraction rule.

        Args:
            name: Column header name.
            match: Built-in keyword or raw regex pattern.
            transform: Optional replacement pattern with group backreferences.
            priority: Extraction priority (higher = first).
            default: Default value if pattern doesn't match.
            group: Legacy explicit group index (0 = full match, 1+ = group).
        """
        rule = ColumnRule(
            name=name,
            match=match,
            transform=transform,
            priority=priority,
            default=default,
            group=group,
        )
        self._rules = tuple(sorted(self._rules + (rule,), key=lambda r: r.priority, reverse=True))
        self._rebuild_dispatch()

    def remove_rule(self, name: str) -> bool:
        """Remove a rule by name.

        Args:
            name: Column rule name to remove.

        Returns:
            True if rule was found and removed.
        """
        for i, rule in enumerate(self._rules):
            if rule.name == name:
                self._rules = self._rules[:i] + self._rules[i + 1 :]
                self._rebuild_dispatch()
                return True
        return False

    def get_rules(self) -> list[ColumnRule]:
        """Get all rules sorted by priority (highest first).

        Returns:
            A fresh list copy; mutating it does not affect the extractor.
        """
        return list(self._rules)

    def extract_all(
        self,
        filename: str,
        column_names: tuple[str, ...],
        attrs: FileAttrs | None = None,
    ) -> dict[str, str]:
        """Extract all column values for a filename.

        Attribute keyword rules resolve from ``attrs`` (each rule's default
        when ``attrs`` is ``None``); the ``path`` keyword resolves to the
        parent directory of the display path; everything else uses the
        configured regex rule.

        Args:
            filename: The filename (or display path) to extract values from.
            column_names: Ordered list of column names to extract.
            attrs: Optional stat snapshot consumed by attribute keyword rules
                (``size``, ``size_bytes``, ``modified``, ``created``).

        Returns:
            Dictionary mapping column names to extracted values.
        """
        result: dict[str, str] = {}

        # Immutable snapshot: safe to read concurrently even if a mutation
        # reassigns self._dispatch in another thread (#296). The name →
        # (kind, rule, translated) table is read once per extract_all call
        # instead of rebuilding a dict per file.
        dispatch = self._dispatch

        for col_name in column_names:
            entry = dispatch.get(col_name)
            if entry is not None:
                kind, rule, translated = entry
                if kind == "attribute":
                    # Attribute keyword: value comes from the stat snapshot,
                    # short-circuiting before the regex machinery.
                    result[col_name] = rule.extract_attr(attrs)
                elif kind == "path":
                    # `path` keyword: parent directory of the display path,
                    # string-derived (no stat); transform is ignored.
                    result[col_name] = str(Path(filename).parent)
                else:
                    # Regex rule with its pre-translated transform (#296).
                    result[col_name] = rule.extract(filename, translated)
            elif col_name == "File":
                # Special case: File column always returns the full filename
                result[col_name] = filename
            else:
                # Unknown column: empty value
                result[col_name] = ""

        return result

    def has_attribute_rules(self, column_names: tuple[str, ...]) -> bool:
        """Check whether any requested column is backed by an attribute rule.

        Used to gate worker-side stat collection: a scan only needs a
        :class:`~profiles.core.processing.file_metadata.FileAttrs` snapshot
        when a rendered column actually demands one.  ``path`` rules do
        **not** count — they are string-derived and never stat.

        Args:
            column_names: Column names the caller intends to render.

        Returns:
            True only if a rule whose name is in ``column_names`` is an
            attribute rule.
        """
        # Snapshot lookup (#296): the attribute-name set is maintained in
        # _rebuild_dispatch, so this is a set membership test per name —
        # no per-rule scan.
        return any(name in self._attribute_names for name in column_names)

    def clear_rules(self) -> None:
        """Remove all extraction rules."""
        self._rules = ()
        self._rebuild_dispatch()


def load_column_rules_from_config(column_config: str) -> ColumnExtractor:
    """Load column rules from .profiles COLUMN_DEFINITIONS string.

    Format:
        name:pattern:group:priority:default,name2:pattern2:group2:priority2:default2

    Example:
        "File:.*:0:100::Version:_V(.+):1:10::Device:Device_([A-Z0-9]+):1:5::"

    Args:
        column_config: Comma-separated column definitions.

    Returns:
        Configured ColumnExtractor instance.
    """
    extractor = ColumnExtractor()

    if not column_config.strip():
        # Default rules if none specified
        extractor.add_rule("File", r".+", group=0, priority=100)
        extractor.add_rule("Version", r"_V(.+)", group=1, priority=10)
        return extractor

    for definition in column_config.split(","):
        definition = definition.strip()
        if not definition:
            continue

        parts = definition.split(":")
        if len(parts) < 2:
            continue

        name = parts[0].strip()
        pattern = parts[1].strip()

        group = int(parts[2]) if len(parts) > 2 and parts[2].strip() else 1
        priority = int(parts[3]) if len(parts) > 3 and parts[3].strip() else 0
        default = parts[4].strip() if len(parts) > 4 else ""

        extractor.add_rule(name, pattern, group=group, priority=priority, default=default)

    return extractor
