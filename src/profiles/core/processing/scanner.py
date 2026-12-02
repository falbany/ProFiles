"""File scanning and processing pipeline.

Extracted from ``profiles.gui.main_window`` so that the same scanning
and filtering logic is available to CLI and future TUI front-ends.
"""

from __future__ import annotations

import concurrent.futures
import contextlib
import logging
import os
import time
from collections.abc import Callable, Iterator, Sequence
from pathlib import Path
from typing import NamedTuple, TypeVar

from profiles.core.config import service as config_service
from profiles.core.config.models import AppConfig, ColumnConfiguration
from profiles.core.processing.column_extractor import ColumnExtractor
from profiles.core.processing.file_classifier import (
    _build_column_extractor,
    _extract_columns_with_defaults,
    get_file_info,
)
from profiles.core.processing.file_metadata import FileAttrs, collect_file_attrs
from profiles.core.telemetry import events as _events
from profiles.core.telemetry.metrics import ScanTimer
from profiles.utils.file_utils import (
    DEFAULT_MAX_SEARCH_DEPTH,  # noqa: F401  (re-export)
    scan_directory,
    suffix_of_name,
)
from profiles.utils.search_parser import (
    compile_query,
    match_file,
    query_needs_attributes,
    tokenize,
)

# Thread pool configuration for parallel file processing
_MAX_PROCESSING_WORKERS = min(32, (os.cpu_count() or 1) * 2)

# Files at/above this count are processed through the thread pool.
_PARALLEL_THRESHOLD = 100

# Batched-dispatch target of the parallel processing path (#292): each
# worker gets about this many chunk tasks, so batches just above the
# threshold still spread across the pool while large scans create a few
# dozen futures instead of one per file.
_CHUNKS_PER_WORKER = 4

# Adaptive stat strategy of attribute-operator queries (#293). The first
# _STAT_SAMPLE_SIZE stats run inline while timing them; a per-stat
# latency above _STAT_PROMOTE_S says the mount is high-latency (SMB/NFS,
# ~0.5-2ms per stat — first-class per issue #223) and the rest of the
# scan buffers candidates into _STAT_BATCH-sized groups statted through
# a thread pool. Local disks stat at ~6µs and stay inline forever —
# measured 2x FASTER than pooling there (thread dispatch dominates).
_STAT_SAMPLE_SIZE = 32
_STAT_PROMOTE_S = 100e-6
_STAT_BATCH = 256

logger = logging.getLogger(__name__)

T = TypeVar("T")


class ScannedFile(NamedTuple):
    """A processed and filtered file entry ready for display / launch.

    Attributes:
        rel_path: Path relative to the scanned directory (display path).
        version: Extracted version string (may be empty).
        path: Full filesystem path to the file.
    """

    rel_path: str
    version: str
    path: Path

    @property
    def filename(self) -> str:
        """Read-only alias for :attr:`rel_path` (pre-rename name)."""
        return self.rel_path


class ScannedFileDynamic(NamedTuple):
    """A processed and filtered file entry with dynamic column values.

    Attributes:
        path: Full filesystem path to the file.
        column_values: Dictionary mapping column names to extracted values.
        rel_path: Path relative to the scanned directory (for global search).
        attrs: Optional stat snapshot backing attribute columns and \
operator-filtered rows; ``None`` when the scan never needed one.
    """

    path: Path
    column_values: dict[str, str]
    rel_path: str
    attrs: FileAttrs | None = None


def is_simple_extension(ext: str) -> bool:
    """Check whether *ext* is a simple extension (no search operators).

    A "simple" extension is plain text without ``OR``, ``-``, ``+``, or
    implicit-AND (space) operators.  Quoted strings that resolve to one
    token are also considered simple.
    """
    stripped = ext.strip()
    if not stripped or stripped.lower() == "all":
        return True
    tokens = tokenize(stripped)
    if not tokens:
        # Quote-only extension ("" / "   "): tokens were all empty → simple.
        return True
    if len(tokens) != 1:
        return False
    token = tokens[0]
    return not (token.startswith("-") or token.startswith("+"))


def _merge_unique(*seqs: Sequence[str] | None) -> tuple[str, ...]:
    """Concatenate sequences, drop duplicates, keep first-seen order."""
    seen: set[str] = set()
    merged: list[str] = []
    for seq in seqs:
        if not seq:
            continue
        for pattern in seq:
            if pattern not in seen:
                seen.add(pattern)
                merged.append(pattern)
    return tuple(merged)


def _resolve_scan_config(
    directory: str,
    recursive: bool,
    exclude_dirs: Sequence[str] | None,
    exclude_files: Sequence[str] | None,
    config: AppConfig | None,
    *,
    recursive_override: bool | None = None,
    max_depth_override: int | None = None,
) -> tuple[bool, int, tuple[str, ...], tuple[str, ...]]:
    """Resolve effective search configuration for a directory.

    Recursive intent: ``recursive_override`` (explicit request-time
    intent, when not ``None``) → the ``recursive`` param. Callers derive
    recursion from the effective depth (issue #253: ``max_search_depth``
    is the sole depth/recursion control).

    Depth precedence: ``max_depth_override`` (explicit request-time
    intent, when not ``None``) → ``active.max_search_depth`` (matching
    machine/directory config entry, when defined) →
    ``config.max_search_depth`` → ``DEFAULT_MAX_SEARCH_DEPTH``.
    """
    active = config_service.find_active_config(config, directory) if config else None
    eff_recursive = recursive_override if recursive_override is not None else recursive
    eff_depth = (
        max_depth_override
        if max_depth_override is not None
        else (
            active.max_search_depth
            if (active and active.max_search_depth is not None)
            else (config.max_search_depth if config else DEFAULT_MAX_SEARCH_DEPTH)
        )
    )

    eff_exclude_dirs = _merge_unique(
        config.search_exclude_dirs if config else None,
        exclude_dirs,
        active.search_exclude_dirs if active else None,
    )
    eff_exclude_files = _merge_unique(
        config.search_exclude_files if config else None,
        exclude_files,
        active.search_exclude_files if active else None,
    )

    return eff_recursive, eff_depth, eff_exclude_dirs, eff_exclude_files


def effective_search_boundary(
    directory: str,
    config: AppConfig | None,
    *,
    recursive: bool,
    max_depth_override: int | None = None,
) -> tuple[int, tuple[str, ...]]:
    """Resolve the effective search boundary ``(max_depth, exclude_dirs)``.

    Public, thin wrapper over :func:`_resolve_scan_config`: the depth and
    exclusion patterns returned are exactly the ones a scan of *directory*
    would apply (active machine/directory entry → ``config`` → defaults).
    The watch-mode probe (issue #223) uses it to sample the same tree a
    scan of the same root would walk.

    Args:
        directory: Root directory the boundary applies to.
        config: Optional application configuration for the merge.
        recursive: Whether the search descends below the root. A
            non-recursive boundary forces depth ``0`` (root only) while
            keeping the merged excludes.
        max_depth_override: Explicit depth override; \
``None`` = defer to config-entry/config/default precedence.

    Returns:
        Tuple ``(max_depth, exclude_dirs)`` — depth levels below the
        root, and the merged directory-exclusion patterns.
    """
    (
        _eff_recursive,
        eff_depth,
        eff_exclude_dirs,
        _eff_exclude_files,
    ) = _resolve_scan_config(
        directory,
        True,
        None,
        None,
        config,
        max_depth_override=max_depth_override,
    )
    return (eff_depth if recursive else 0, eff_exclude_dirs)


#: A resolved scan config: ``(effective_recursive, effective_depth,
#: effective_exclude_dirs, effective_exclude_files)`` — the exact tuple
#: :func:`_resolve_scan_config` returns. Pre-resolving the first root once
#: (shared by the log line and the walk) is #298.2.
ResolvedScanConfig = tuple[bool, int, tuple[str, ...], tuple[str, ...]]


def _extension_filter(extension: str) -> Callable[[str], bool] | None:
    """Build a file-name predicate for *extension*, or ``None`` when not filtering.

    ``"all"`` (case-insensitive) and an empty expression mean "no extension
    filter": everything is a candidate. The query is compiled once (#297) so
    the per-name predicate is a substring test on pre-lowered terms rather
    than a ``lru_cache`` lookup + ``match_filter`` re-dispatch per file.
    """
    stripped = extension.strip()
    if not stripped or stripped.lower() == "all":
        return None

    predicate = compile_query(extension)

    def _predicate(name: str) -> bool:
        # Substring (D1) matching on the file name's full compound suffix.
        return predicate(suffix_of_name(name))

    return _predicate


def _canonical_root(directory: str) -> Path:
    """Resolve a scan root once; fall back to ``abspath`` if resolve fails.

    Multi-root dedupe (#298.1) canonicalizes each *root* once instead of
    resolving every candidate file (a realpath walk with several syscalls
    per file). Overlapping roots, duplicate roots, ``.``/``..`` spellings
    and root-level symlink aliases all collapse to the same canonical
    prefix. A root that cannot be resolved still scans via its absolute
    path; it never emits ``SCAN_SKIPPED`` (per-file resolve skips are gone).
    """
    try:
        return Path(directory).resolve()
    except OSError:
        return Path(os.path.abspath(directory))


def _root_prefix(base_path: Path) -> str:
    """Prefix that :func:`scan_directory` prepends to files under *base_path*.

    ``Path(".")`` normalizes ``./x`` to ``x`` (empty prefix); filesystem roots
    (``/``, ``C:\\``) already end with ``os.sep``; every other root joins with
    one ``os.sep``.
    """
    base_str = str(base_path)
    if base_str == ".":
        return ""
    return base_str if base_str.endswith(os.sep) else base_str + os.sep


def _canonical_prefix(directory: str) -> str:
    """Case-normalized canonical prefix with a single trailing ``os.sep``."""
    canon = os.path.normcase(str(_canonical_root(directory)))
    return canon if canon.endswith(os.sep) else canon + os.sep


def _dedupe_key(path_str: str, root_prefix: str, canonical_prefix: str) -> str:
    """Canonical, case-normalized key for a file under one scan root.

    Rewrites the (unresolved) *root_prefix* to the *canonical_prefix* so
    the same physical file reached through different root spellings yields
    the same key, then ``os.path.normcase`` folds case (Windows) so
    ``A/x`` and ``a/x`` dedupe. Relative paths from ``Path(".")`` carry an
    empty *root_prefix* and attach directly to *canonical_prefix*. Files
    not under *root_prefix* key by their own (normalized) path.
    """
    if not root_prefix:
        key = path_str if os.path.isabs(path_str) else canonical_prefix + path_str
    elif path_str.startswith(root_prefix):
        key = canonical_prefix + path_str[len(root_prefix) :]
    else:
        key = path_str
    return os.path.normcase(key)


def _register_canonical_path(key: str, seen_paths: set[str]) -> bool:
    """Register *key*; return ``False`` on a dedupe collision (not a skip).

    A collision is never a skip: it emits no event and never counts toward
    ``skipped=N`` (#268 §4, Review Focus 5).
    """
    if key in seen_paths:
        return False
    seen_paths.add(key)
    return True


# pylint: disable=too-many-arguments
# Mirrors the scan_* configuration kwargs plus the pre-resolved first-root tuple (#298.2).
def _iter_directory_files(
    directory: str,
    *,
    extension: str,
    recursive: bool,
    exclude_dirs: Sequence[str] | None,
    exclude_files: Sequence[str] | None,
    config: AppConfig | None,
    recursive_override: bool | None = None,
    max_depth_override: int | None = None,
    count_skip: Callable[[], None] | None = None,
    resolved: ResolvedScanConfig | None = None,
) -> list[Path]:
    """Scan one root directory and return file paths passing the scan config.

    The extension filter is pushed into the scan: names that cannot pass
    the extension never become Path objects (Task 7). Scan-level errors
    are reported via ``SCAN_SKIPPED`` by :func:`scan_directory` itself;
    *count_skip* runs once per emission so the pipeline's ``skipped=N``
    total matches exactly what was logged (#268 §4).
    Both overrides thread straight into :func:`_resolve_scan_config`;
    *max_depth_override* is an explicit depth override; ``None`` = defer
    to config-entry/config/default precedence.

    *resolved* (when provided) is the pre-resolved scan config for this
    root, reused instead of calling :func:`_resolve_scan_config` again
    (#298.2) — the pipeline resolves the first root once and shares the
    tuple between the log line and the walk.
    """
    if resolved is None:
        resolved = _resolve_scan_config(
            directory,
            recursive,
            exclude_dirs,
            exclude_files,
            config,
            recursive_override=recursive_override,
            max_depth_override=max_depth_override,
        )
    (
        effective_recursive,
        effective_depth,
        effective_exclude_dirs,
        effective_exclude_files,
    ) = resolved

    def _on_entry_skip(path: str, error: str) -> None:
        if count_skip is not None:
            count_skip()
        _events.scan_skipped(logger, path=path, error=error)

    return scan_directory(
        directory,
        "",
        recursive=effective_recursive,
        exclude_dirs=effective_exclude_dirs,
        exclude_files=effective_exclude_files,
        max_depth=effective_depth,
        on_skip=_on_entry_skip,
        name_filter=_extension_filter(extension),
    )


# pylint: disable=too-many-arguments,too-many-locals
# Shared pipeline: mirrors the kwargs of the public scan_* functions
# (facade kwargs also count as pylint locals).
def _flush_stat_batch(
    batch: list[tuple[Path, str, str]],
    pool: concurrent.futures.ThreadPoolExecutor,
    query: str,
) -> Iterator[tuple[Path, str, str, FileAttrs | None]]:
    """Stat one buffered batch through *pool* and yield matches in order.

    Every stat in the batch is its own future, all submitted before the
    first result is awaited — the whole batch is in flight across the
    pool at once, which is the entire point of batch mode: per-future
    overhead (~3-5µs) is noise against the ≥100µs-per-stat latency that
    promoted this scan (a one-task-per-batch shape would stat the batch
    serially inside the task and gain nothing over the inline path —
    measured 0% on a simulated 1ms mount). Candidates yield in
    submission order. A candidate whose stat fails (deleted mid-scan)
    carries ``attrs=None`` — its attribute terms evaluate False, exactly
    like the inline path (#227).
    """
    futures = [pool.submit(collect_file_attrs, candidate[0]) for candidate in batch]
    for (file_path, display_path, full_suffix), future in zip(batch, futures, strict=True):
        attrs = future.result()
        if not match_file(display_path, query, attrs):
            continue
        yield file_path, display_path, full_suffix, attrs


def _stat_candidates(
    candidates: Iterator[tuple[Path, str, str]],
    query: str,
) -> Iterator[tuple[Path, str, str, FileAttrs | None]]:
    """Match attribute-operator candidates with adaptive stat collection (#293).

    The zero-stat gate (#227) routes here only when *query* genuinely
    needs a stat snapshot per candidate. The strategy adapts to the
    filesystem's latency once per scan:

    - **inline** (the default, and forever on local disks): one stat per
      candidate on the walk thread — measured fastest where a stat costs
      microseconds and thread dispatch would dominate;
    - **parallel batches**: once the sampled per-stat latency crosses
      ``_STAT_PROMOTE_S`` (network mounts: ~0.5–2ms per stat on
      SMB/NFS), candidates buffer into ``_STAT_BATCH``-sized groups
      statted through a thread pool. Yields stay in walk order.

    Trailing candidates of a parallel-mode scan flush at end of walk, so
    progress callbacks (fed from the pipeline's yield loop) advance in
    batch-sized steps only in that mode — invisible at network-mount
    scan rates, and never on local disks (inline mode yields per
    candidate, unchanged).

    Args:
        candidates: Pre-stat ``(file_path, display_path, full_suffix)``
            triples that passed the extension filter.
        query: The attribute-operator filter expression.

    Yields:
        ``(file_path, display_path, full_suffix, attrs)`` for every
        candidate matching *query*, in walk order.
    """
    pool: concurrent.futures.ThreadPoolExecutor | None = None
    sampled = 0
    sampled_elapsed = 0.0
    batch: list[tuple[Path, str, str]] = []
    try:
        for candidate in candidates:
            if pool is None and sampled < _STAT_SAMPLE_SIZE:
                # Sampling phase: stat inline while timing the mount.
                start = time.perf_counter()
                attrs = collect_file_attrs(candidate[0])
                sampled_elapsed += time.perf_counter() - start
                sampled += 1
                if sampled == _STAT_SAMPLE_SIZE and sampled_elapsed / sampled > _STAT_PROMOTE_S:
                    pool = concurrent.futures.ThreadPoolExecutor(
                        max_workers=_MAX_PROCESSING_WORKERS
                    )
                if not match_file(candidate[1], query, attrs):
                    continue
                yield candidate + (attrs,)
                continue
            if pool is None:
                # Local-disk regime: stat inline, as before #293.
                attrs = collect_file_attrs(candidate[0])
                if not match_file(candidate[1], query, attrs):
                    continue
                yield candidate + (attrs,)
            else:
                # High-latency regime: buffer, stat through the pool.
                batch.append(candidate)
                if len(batch) < _STAT_BATCH:
                    continue
                yield from _flush_stat_batch(batch, pool, query)
                batch.clear()
        if pool is not None and batch:
            yield from _flush_stat_batch(batch, pool, query)
    finally:
        if pool is not None:
            # A generator abandoned mid-scan must not leak workers.
            pool.shutdown(wait=False)


def _scan_and_filter(
    directories: Sequence[str] | str,
    *,
    extension: str = "",
    filter_text: str = "",
    recursive: bool = False,
    exclude_dirs: Sequence[str] | None = None,
    exclude_files: Sequence[str] | None = None,
    config: AppConfig | None = None,
    recursive_override: bool | None = None,
    max_depth_override: int | None = None,
    count_skip: Callable[[], None] | None = None,
    first_resolved: ResolvedScanConfig | None = None,
) -> Iterator[tuple[Path, str, str, FileAttrs | None]]:
    """Shared scanning + filtering generator used by all ``scan_*`` functions.

    Yields ``(file_path, display_path, full_suffix, attrs)`` for every file
    that passes both the extension and keyword filters.

    When *filter_text* carries attribute operators (``size:>1mb`` …), each
    extension-passing candidate is statted **once** — via
    :func:`collect_file_attrs`, the only stat path added by #227 — through
    the latency-adaptive stage :func:`_stat_candidates` (inline on local
    disks, parallel batches once the mount proves high-latency, #293),
    and the snapshot rides along on the candidate tuple. Plain and
    substring-only queries never stat (zero-stat gate: ``attrs`` is
    ``None`` everywhere).

    Args:
        directories: Filesystem path(s) to scan.
        extension: Extension filter expression (supports operators).
        filter_text: Keyword filter expression (supports operators).
        recursive: Whether to descend into subdirectories.
        exclude_dirs: Directory names to skip during recursion.
        exclude_files: File name glob patterns to skip during scanning.
        config: Optional AppConfig for overrides and excludes.
        recursive_override: Explicit recursive-search override; \
``None`` = defer to config-entry/param precedence.
        max_depth_override: Explicit depth override; \
``None`` = defer to config-entry/config/default precedence.
        count_skip: Zero-arg callback invoked once per ``SCAN_SKIPPED`` \
emission during the walk, so the caller can total them into the scan \
line's ``skipped=N`` field (#268 §4). Dedupe collisions are not skips \
and never invoke it. Must not raise.
        first_resolved: Pre-resolved scan config for the **first non-empty** \
root, threaded from the pipeline so the log line and the walk share one \
resolution instead of resolving it twice (#298.2). ``None`` lets every root \
resolve once inside its own per-root error scope.

    Yields:
        Tuples of (absolute Path, display path str, full suffix str, \
stat snapshot or ``None``). When multiple directories are provided, \
files are deduplicated by their absolute path (so identical files \
reached via different paths will only be yielded once).
    """
    directory_list = [directories] if isinstance(directories, str) else list(directories)
    seen_paths: set[str] = set()
    # Deduplicate only when several roots could yield the same file
    # (e.g. ``A`` and ``A/sub``); a single root cannot repeat itself.
    dedupe = len(directory_list) > 1

    # Dedupe canonicalization (#298.1): each root is resolved ONCE (not per
    # file), and a file's dedupe key is its root-relative path with the root
    # rewritten to its canonical form, then normcase'd. Overlapping roots,
    # duplicate roots, ``.``/``..`` spellings and root-level symlink aliases
    # all collapse to the same key; there are no per-file syscalls.
    canonical_prefixes = (
        {directory: _canonical_prefix(directory) for directory in directory_list if directory}
        if dedupe
        else {}
    )
    # Track the first non-empty root: it is the one whose pre-resolved config
    # (``first_resolved``) the pipeline shares with the log line (#298.2).
    # Empty entries are skipped by the walk, so a literal index-0 check would
    # misattribute the tuple when the first entry is empty.
    first_root: str | None = None

    # The query is identical for every directory: decide once per scan
    # whether candidates need a stat snapshot (#227 zero-stat gate).
    collect_attrs = bool(filter_text) and query_needs_attributes(filter_text)

    if not collect_attrs:
        # The display filter is compiled once per scan (#297): the per-file
        # check is then a substring test on pre-lowered terms, not a lru_cache
        # lookup + match_filter re-dispatch.
        compiled_filter = compile_query(filter_text) if filter_text else None
        # Fast path — plain and substring-only scans keep the original
        # single-generator shape (walk → dedupe → display → filter →
        # yield, #227 zero-stat gate). Routing them through the attr
        # stage's extra generator hop cost ~5% on the plain scenario,
        # so the two-stage structure below is reserved for queries that
        # actually need a stat per candidate (#293).
        for directory in directory_list:
            if not directory:
                continue
            if first_root is None:
                first_root = directory
            try:
                base_path = Path(directory)
                root_prefix = _root_prefix(base_path) if dedupe else ""
                canon_prefix = canonical_prefixes[directory] if dedupe else ""
                files = _iter_directory_files(
                    directory,
                    extension=extension,
                    recursive=recursive,
                    exclude_dirs=exclude_dirs,
                    exclude_files=exclude_files,
                    config=config,
                    recursive_override=recursive_override,
                    max_depth_override=max_depth_override,
                    count_skip=count_skip,
                    resolved=first_resolved if directory == first_root else None,
                )
                for file_path in files:
                    full_suffix = "".join(file_path.suffixes)

                    if dedupe and not _register_canonical_path(
                        _dedupe_key(str(file_path), root_prefix, canon_prefix),
                        seen_paths,
                    ):
                        continue

                    display_path = _compute_display_path(file_path, base_path)

                    if compiled_filter is not None and not compiled_filter(display_path):
                        continue
                    yield file_path, display_path, full_suffix, None
            except Exception as e:
                _events.scan_failed(logger, directory=directory, error=str(e))
        return

    def _collect_candidates() -> Iterator[tuple[Path, str, str]]:
        """Walk every root, yielding extension-passing pre-stat candidates.

        Feeder of the attribute-operator stage: triples are yielded
        UNMATCHED — the match needs the stat snapshot, which
        :func:`_stat_candidates` collects and applies (#293).
        """
        nonlocal first_root
        for directory in directory_list:
            if not directory:
                continue
            if first_root is None:
                first_root = directory
            try:
                base_path = Path(directory)
                root_prefix = _root_prefix(base_path) if dedupe else ""
                canon_prefix = canonical_prefixes[directory] if dedupe else ""
                files = _iter_directory_files(
                    directory,
                    extension=extension,
                    recursive=recursive,
                    exclude_dirs=exclude_dirs,
                    exclude_files=exclude_files,
                    config=config,
                    recursive_override=recursive_override,
                    max_depth_override=max_depth_override,
                    count_skip=count_skip,
                    resolved=first_resolved if directory == first_root else None,
                )
                for file_path in files:
                    full_suffix = "".join(file_path.suffixes)

                    if dedupe and not _register_canonical_path(
                        _dedupe_key(str(file_path), root_prefix, canon_prefix),
                        seen_paths,
                    ):
                        continue

                    yield file_path, _compute_display_path(file_path, base_path), full_suffix
            except Exception as e:
                _events.scan_failed(logger, directory=directory, error=str(e))

    yield from _stat_candidates(_collect_candidates(), filter_text)


def _compute_display_path(file_path: Path, base_path: Path) -> str:
    """Compute the display path relative to *base_path*.

    Falls back to the absolute path when the file is outside *base_path*.

    The prefix strip replaces ``Path.relative_to`` on the scan hot path
    (#291): the ``os.sep``-suffixed prefix rules out partial-component
    matches, so the two agree everywhere ``relative_to`` succeeds, and
    the absolute fallback covers exactly its ``ValueError`` branch.
    Measured ~50x cheaper per candidate (17.6µs vs 0.33µs/call; the
    ``relative_to`` call was ~54% of profiled plain-scan time).
    """
    prefix = str(base_path) + os.sep
    path_str = str(file_path)
    return path_str[len(prefix) :] if path_str.startswith(prefix) else path_str


def _process_file(
    file_path: Path,
    display_path: str,
    full_suffix: str,
    attrs: FileAttrs | None,
) -> ScannedFile:
    """Process a single file (thread-safe worker).

    Args:
        file_path: Absolute path to the file.
        display_path: Path for display (relative to scan directory).
        full_suffix: Full file suffix (e.g. ``".mttx.lnk"``) used for
            version extraction.
        attrs: Candidate stat snapshot — accepted for the unified worker
            signature and ignored: the plain worker never stats.

    Returns:
        ScannedFile with filename (display path) and version.
    """
    _, version = get_file_info(file_path, full_suffix.lstrip("."))
    return ScannedFile(display_path, version, file_path)


def _process_file_dynamic(
    file_path: Path,
    display_path: str,
    full_suffix: str,
    attrs: FileAttrs | None,
    extractor: ColumnExtractor,
    column_names: tuple[str, ...],
    extension: str,
    needs_attrs: bool,
) -> ScannedFileDynamic:
    """Process a single file for dynamic columns (thread-safe worker).

    The stat snapshot arrives pre-computed when the query carries attribute
    operators (collected once per candidate in the scan loop). When absent
    and a rendered column is attribute-backed, the worker collects it here —
    the only worker-side stat site (#227). *needs_attrs* is the hoisted
    :meth:`ColumnExtractor.has_attribute_rules` verdict, computed once per
    scan by the caller so the worker never re-derives it per file (#296).

    Args:
        file_path: Absolute path to the file.
        display_path: Path for display (relative to scan directory).
        full_suffix: Full file suffix — accepted for the unified worker
            signature; version stripping uses *extension*.
        attrs: Pre-computed stat snapshot, or ``None`` when the scan loop
            did not collect one.
        extractor: Pre-built ColumnExtractor instance.
        column_names: Ordered list of column names to extract.
        extension: File extension for version stripping.
        needs_attrs: Whether any requested column is attribute-backed —
            the hoisted stat-collection gate (#296).

    Returns:
        ScannedFileDynamic with extracted column values and the stat
        snapshot actually used (``None`` when none was needed).
    """
    if attrs is None and needs_attrs:
        attrs = collect_file_attrs(file_path)

    full_path_str = str(display_path)
    column_values = _extract_columns_with_defaults(
        full_path_str, extractor, column_names, extension, attrs
    )

    return ScannedFileDynamic(file_path, column_values, display_path, attrs)


# pylint: disable=too-many-arguments,too-many-locals
# Facade multiplier: mirrors the kwargs of the public scan_* functions
# (facade kwargs also count as pylint locals).
def _run_scan_pipeline(
    directories: Sequence[str] | str,
    *,
    extension: str,
    filter_text: str,
    recursive: bool,
    exclude_dirs: Sequence[str] | None,
    exclude_files: Sequence[str] | None,
    worker: Callable[[Path, str, str, FileAttrs | None], T],
    config: AppConfig | None = None,
    recursive_override: bool | None = None,
    max_depth_override: int | None = None,
    on_progress: Callable[[int], None] | None = None,
    trigger: str = "user",
) -> list[T]:
    """Shared scan → filter → process orchestration for all ``scan_*`` functions.

    Collects candidate files via ``_scan_and_filter``, dispatches them to
    ``_process_files_sequential`` below ``_PARALLEL_THRESHOLD`` files or to
    ``_process_files_parallel`` at/above it, and wraps the whole pipeline
    in the performance timer so every scan emits exactly one
    ``SCAN_COMPLETE`` line (its ``duration_ms``/``rate`` tail appears only
    when metrics are enabled, #268 §1). Every per-entry ``SCAN_SKIPPED``
    emission during collection is counted on the timer and reported as
    the conditional ``skipped=N`` tail of that line (#268 §4). Per-file
    failures are logged and skipped (never fatal) with identical
    semantics on both processing paths, and reported through
    ``ScanMetrics.error_count``.

    Args:
        directories: Filesystem path(s) to scan.
        extension: Extension filter expression (supports operators).
        filter_text: Keyword filter expression (supports operators).
        recursive: Whether to descend into subdirectories.
        exclude_dirs: Directory names to skip during recursion.
        exclude_files: File name glob patterns to skip during scanning.
        worker: Per-file processor \
``(file_path, display_path, full_suffix, attrs) -> T``.
        recursive_override: Explicit recursive-search override; \
``None`` = defer to config-entry/param precedence.
        max_depth_override: Explicit depth override; \
``None`` = defer to config-entry/config/default precedence.
        on_progress: Called with the running count of filter-passing \
candidates during collection. Must not raise.
        trigger: Scan attribution for the SCAN_COMPLETE line (#268 §2): \
``"user"`` (the default) keeps the ``trigger=`` field off the line; \
``"watch"``/``"barcode"``/``"auto"`` render it after the attribution block.

    Returns:
        Processed results in scan order (failing files are skipped).
    """
    # Timer attribution carries the WHOLE root list (issue #257): a
    # multi-root scan logs roots=N instead of posing as a scan of its
    # first folder. Empty entries walk nothing and are dropped. The
    # timer is ALWAYS created when at least one root remains (its cost
    # is two perf_counter reads) so errors/duration are collected and
    # the SCAN_COMPLETE line is emitted for every scan, timing tail
    # included (#268 §1 amendment: metrics are always on).
    roots = [directories] if isinstance(directories, str) else [d for d in directories if d]
    timer = None
    first_resolved: ResolvedScanConfig | None = None
    if roots:
        # Resolve the first root ONCE and share the tuple between the log
        # line and the walk (#298.2): previously the log depth called
        # effective_search_boundary (→ _resolve_scan_config) and the walk
        # resolved the same root again. The depth is independent of
        # recursive/excludes/recursive_override, so first_resolved[1] equals
        # the former effective_search_boundary(...)[0].
        first_resolved = _resolve_scan_config(
            str(roots[0]),
            recursive,
            exclude_dirs,
            exclude_files,
            config,
            recursive_override=recursive_override,
            max_depth_override=max_depth_override,
        )
        timer = ScanTimer(
            roots,
            depth=first_resolved[1],
            extension=extension,
            filter_text=filter_text,
            trigger=trigger,
        )
    timer_cm = timer if timer is not None else contextlib.nullcontext()

    with timer_cm:
        results: list[T] = []
        error_count = 0
        try:
            # Collect all files first (needed for parallel processing);
            # the counting loop reports filter-passing candidates as they
            # are yielded so a caller can surface live progress (#152).
            # Candidates are the worker-input shape: 4-tuples of
            # (file_path, display_path, full_suffix, attrs) (#152, #227).
            files_to_process: list[tuple[Path, str, str, FileAttrs | None]] = []
            for count, candidate in enumerate(
                _scan_and_filter(
                    directories,
                    extension=extension,
                    filter_text=filter_text,
                    recursive=recursive,
                    exclude_dirs=exclude_dirs,
                    exclude_files=exclude_files,
                    config=config,
                    recursive_override=recursive_override,
                    max_depth_override=max_depth_override,
                    # Count each SCAN_SKIPPED emission on the timer so
                    # finish() renders skipped=N (#268 §4). No timer →
                    # no scan line → nothing to count.
                    count_skip=timer.record_skip if timer is not None else None,
                    first_resolved=first_resolved,
                ),
                start=1,
            ):
                files_to_process.append(candidate)
                if on_progress is not None:
                    on_progress(count)

            if files_to_process:
                # Use the thread pool at/above the threshold, inline below
                max_workers = (
                    _MAX_PROCESSING_WORKERS if len(files_to_process) >= _PARALLEL_THRESHOLD else 1
                )
                results, error_count = _process_files(files_to_process, worker, max_workers)

            return results
        finally:
            # Record metrics and close timer; emit the unconditional
            # SCAN_COMPLETE line with its timing tail (always on, #268).
            if timer:
                timer.error_count += error_count
                timer.finish(len(results))


def _process_chunk(
    chunk: Sequence[tuple[Path, str, str, FileAttrs | None]],
    worker: Callable[[Path, str, str, FileAttrs | None], T],
) -> tuple[list[T], int]:
    """Process one contiguous chunk of candidates through *worker* (#292).

    Batched dispatch unit of :func:`_process_files`: identical per-file
    semantics to the inline branch — a raising file is logged via
    ``PROCESSING_FAILED``, counted, and never aborts the rest of its
    chunk — returning results in chunk order so the caller can flatten
    chunks in submission order (output order == input order).
    """
    results: list[T] = []
    error_count = 0
    for file_path, display_path, full_suffix, attrs in chunk:
        try:
            results.append(worker(file_path, display_path, full_suffix, attrs))
        except Exception as exc:
            _events.processing_failed(logger, path=str(file_path), error=str(exc))
            error_count += 1
    return results, error_count


def _process_files(
    files: list[tuple[Path, str, str, FileAttrs | None]],
    worker: Callable[[Path, str, str, FileAttrs | None], T],
    max_workers: int,
) -> tuple[list[T], int]:
    """Process *files* through *worker* — the single processing path.

    With ``max_workers <= 1`` tasks run inline (no pool). Otherwise a
    thread pool processes candidates in chunks (one task per
    ~``len(files) / (max_workers * _CHUNKS_PER_WORKER)`` files, #292)
    and collects chunk results in submission order, so output order
    always matches the input.  Per-file failures are logged via
    ``PROCESSING_FAILED`` and counted, never fatal (identical semantics
    on all modes).

    Args:
        files: List of (file_path, display_path, full_suffix, attrs) tuples.
        worker: Per-file processor (thread-safe when pooling).
        max_workers: 0/1 runs inline; > 1 builds a thread pool.

    Returns:
        Tuple of (results in input order, number of failed files).
    """
    results: list[T] = []
    error_count = 0

    if max_workers <= 1:
        for file_path, display_path, full_suffix, attrs in files:
            try:
                results.append(worker(file_path, display_path, full_suffix, attrs))
            except Exception as exc:
                _events.processing_failed(logger, path=str(file_path), error=str(exc))
                error_count += 1
        return results, error_count

    chunk_size = -(-len(files) // min(len(files), max_workers * _CHUNKS_PER_WORKER))
    with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = [
            executor.submit(_process_chunk, files[start : start + chunk_size], worker)
            for start in range(0, len(files), chunk_size)
        ]
        # Submission order == input order: iterate futures as submitted.
        for future in futures:
            chunk_results, chunk_errors = future.result()
            results.extend(chunk_results)
            error_count += chunk_errors

    return results, error_count


# pylint: disable=too-many-arguments
# Public facade with additive kwargs above the 8-arg design cap.
def scan_and_process(
    directories: Sequence[str] | str,
    *,
    extension: str = "",
    filter_text: str = "",
    recursive: bool = False,
    exclude_dirs: Sequence[str] | None = None,
    exclude_files: Sequence[str] | None = None,
    config: AppConfig | None = None,
    recursive_override: bool | None = None,
    max_depth_override: int | None = None,
    trigger: str = "user",
) -> list[ScannedFile]:
    """Scan directory(ies), process each file, apply filters, return matches.

    Performs the same scanning + filtering pipeline the GUI uses, but
    without any Tkinter dependency.  Callers run this however they like
    (sync in a thread, sync in a subprocess, etc.).

    Args:
        directories: Filesystem path(s) to scan.
        extension: Extension filter expression (supports operators).
        filter_text: Keyword filter expression (supports operators).
        recursive: Whether to descend into subdirectories.
        exclude_dirs: Directory names to skip during recursion.
        exclude_files: File name glob patterns to skip during scanning.
        config: Optional AppConfig for scan boundaries/exclusions.
        recursive_override: Explicit recursive-search override; \
``None`` = defer to config-entry/param precedence.
        max_depth_override: Explicit depth override; \
``None`` = defer to config-entry/config/default precedence.
        trigger: Scan attribution for the SCAN_COMPLETE line (#268 §2); \
``"user"`` (default) keeps the ``trigger=`` field off the line.

    Returns:
        List of ``ScannedFile`` entries that pass both filters (files that
        fail per-file processing are logged and skipped).
    """
    return _run_scan_pipeline(
        directories,
        extension=extension,
        filter_text=filter_text,
        recursive=recursive,
        exclude_dirs=exclude_dirs,
        exclude_files=exclude_files,
        worker=_process_file,
        config=config,
        recursive_override=recursive_override,
        max_depth_override=max_depth_override,
        trigger=trigger,
    )


# pylint: disable=too-many-arguments
# Public facade mirroring the column config surface; kwargs are additive.
def scan_and_process_dynamic(
    directories: Sequence[str] | str,
    *,
    extension: str = "",
    filter_text: str = "",
    recursive: bool = False,
    exclude_dirs: Sequence[str] | None = None,
    exclude_files: Sequence[str] | None = None,
    column_names: tuple[str, ...] = ("File",),
    columns: dict[str, ColumnConfiguration] | None = None,
    config: AppConfig | None = None,
    recursive_override: bool | None = None,
    max_depth_override: int | None = None,
    on_progress: Callable[[int], None] | None = None,
    trigger: str = "user",
) -> list[ScannedFileDynamic]:
    """Scan directory(ies) with dynamic column extraction.

    Similar to scan_and_process but uses dynamic column extraction rules
    to populate multiple columns based on regex patterns.

    Args:
        directories: Filesystem path(s) to scan.
        extension: Extension filter expression (supports operators).
        filter_text: Keyword filter expression (supports operators).
        recursive: Whether to descend into subdirectories.
        exclude_dirs: Directory names to skip during recursion.
        exclude_files: File name glob patterns to skip during scanning.
        column_names: Ordered list of column names to extract.
        columns: Dictionary of ColumnConfiguration objects from config.
        config: Optional AppConfig for scan boundaries/exclusions.
        recursive_override: Explicit recursive-search override; \
``None`` = defer to config-entry/param precedence.
        max_depth_override: Explicit depth override; \
``None`` = defer to config-entry/config/default precedence.
        on_progress: Called with the running count of filter-passing \
candidates during collection. Must not raise.
        trigger: Scan attribution for the SCAN_COMPLETE line (#268 §2); \
``"user"`` (default) keeps the ``trigger=`` field off the line.

    Returns:
        List of ``ScannedFileDynamic`` entries with column values (files
        that fail per-file processing are logged and skipped).
    """
    extractor = _build_column_extractor(columns, column_names)
    # Hoist the stat-collection gate once per scan (#296): the worker no
    # longer re-derives has_attribute_rules for every file.
    needs_attrs = extractor.has_attribute_rules(column_names)

    def dynamic_worker(
        file_path: Path, display_path: str, full_suffix: str, attrs: FileAttrs | None
    ) -> ScannedFileDynamic:
        return _process_file_dynamic(
            file_path,
            display_path,
            full_suffix,
            attrs,
            extractor,
            column_names,
            extension,
            needs_attrs,
        )

    return _run_scan_pipeline(
        directories,
        extension=extension,
        filter_text=filter_text,
        recursive=recursive,
        exclude_dirs=exclude_dirs,
        exclude_files=exclude_files,
        worker=dynamic_worker,
        config=config,
        recursive_override=recursive_override,
        max_depth_override=max_depth_override,
        on_progress=on_progress,
        trigger=trigger,
    )
