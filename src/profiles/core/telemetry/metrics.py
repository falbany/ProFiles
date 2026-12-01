"""Telemetry module — scan performance metrics.

Provides timing instrumentation for file scan operations:

- ``ScanMetrics``: dataclass describing one scan (duration, throughput...).
- ``ScanTimer``: context manager that times a scan and logs the metrics.
"""

from __future__ import annotations

import logging
import threading
import time
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

from profiles.core.telemetry.events import scan_complete
from profiles.utils.file_utils import DEFAULT_MAX_SEARCH_DEPTH

logger = logging.getLogger("profiles")  # Use parent logger directly for proper propagation


@dataclass
class ScanMetrics:
    """Metrics for a file scan operation."""

    directory: str
    file_count: int
    duration_ms: float
    files_per_second: float
    depth: int
    error_count: int = 0
    # Number of filesystem roots the scan merged (#255); 1 for a plain
    # single-folder scan. Surfaced in to_dict()/the log only when > 1, so
    # single-root consumers keep today's exact shape (issue #257).
    root_count: int = 1

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary for logging/serialization."""
        result: dict[str, Any] = {
            "directory": self.directory,
            "file_count": self.file_count,
            "duration_ms": self.duration_ms,
            "files_per_second": self.files_per_second,
            "depth": self.depth,
            "error_count": self.error_count,
        }
        if self.root_count > 1:
            result["root_count"] = self.root_count
        return result


class ScanTimer:
    """Context manager for timing scan operations."""

    def __init__(
        self,
        directory: str | Sequence[str],
        depth: int = DEFAULT_MAX_SEARCH_DEPTH,
        extension: str = "*",
        filter_text: str = "",
        trigger: str = "user",
    ) -> None:
        # Roots attribution (issue #257): a multi-root scan passes the
        # whole root list. ``directory`` stays the FIRST root so single-
        # root timers keep today's value byte-identically; ``root_count``
        # is what lets the log tell a merged pass apart from a scan of
        # that first folder.
        self.roots = (directory,) if isinstance(directory, str) else tuple(directory)
        self.directory = self.roots[0] if self.roots else ""
        self.root_count = len(self.roots)
        self.depth = depth
        self.extension = extension
        self.filter_text = filter_text
        # Scan attribution (issue #268 §2): WHY the scan ran — "user" (the
        # default) or a machine-issued rescan kind ("watch"/"barcode"/"auto").
        self.trigger = trigger
        self.start_time: float | None = None
        self.end_time: float | None = None
        self.file_count: int = 0
        self.error_count: int = 0
        # Per-entry skip counter (issue #268 §4): bumped once per
        # SCAN_SKIPPED emission during the walk via ``record_skip`` and
        # passed straight into ``scan_complete`` by ``finish`` (NOT
        # carried on ScanMetrics — the timer is the source of truth).
        # Lock-guarded (fix I-1): ``scan_directory``'s parallel walk
        # invokes the skip callback from ThreadPoolExecutor workers (one
        # subtree per future), so the read-modify-write must be
        # serialized or SCAN_COMPLETE under-reports the WARNING lines
        # actually emitted — exactly in the skip-flood case the field
        # exists for.
        self.skipped: int = 0
        self._skip_lock = threading.Lock()

    def __enter__(self) -> ScanTimer:
        self.start_time = time.perf_counter()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:  # type: ignore
        self.end_time = time.perf_counter()
        if exc_type is not None:
            self.error_count += 1

    def record_files(self, count: int) -> None:
        """Record the number of files found."""
        self.file_count = count

    def record_skip(self) -> None:
        """Count one per-entry skip (one SCAN_SKIPPED emission) — issue #268 §4.

        Called by the scan pipeline at each skip emit site; the total is
        rendered as the conditional ``skipped=N`` tail of SCAN_COMPLETE.
        Thread-safe (fix I-1): ``scan_directory``'s parallel walk calls
        this from worker threads, so the increment is lock-guarded — a
        lost increment would make the summary line contradict the
        WARNING records already emitted. Reads in :meth:`finish` are
        safe without the lock: every skip is recorded before the scan
        generator is fully consumed and the pipeline closes the timer.
        """
        with self._skip_lock:
            self.skipped += 1

    def get_metrics(self) -> ScanMetrics | None:
        """Get scan metrics if completed."""
        if self.start_time is None or self.end_time is None:
            return None

        duration_ms = (self.end_time - self.start_time) * 1000
        files_per_second = self.file_count / ((self.end_time - self.start_time) or 1)

        return ScanMetrics(
            directory=self.directory,
            file_count=self.file_count,
            duration_ms=duration_ms,
            files_per_second=files_per_second,
            depth=self.depth,
            error_count=self.error_count,
            root_count=self.root_count,
        )

    def finish(self, file_count: int, *, metrics: bool = True) -> ScanMetrics | None:
        """Record the final file count, stop the timer, and emit SCAN_COMPLETE.

        Convenience wrapper for the common end-of-scan sequence:
        record count, close timer, emit the structured log line.

        Args:
            file_count: Number of files found by the scan.
            metrics: When True (default) the computed ``duration_ms``/``rate``
                tail is appended to the SCAN_COMPLETE line; when False the
                line is still emitted but without the timing tail (issue
                #268 §1: the scan line is unconditional, the timing
                fields are what ``scan_metrics`` gates). The
                :class:`ScanMetrics` object is computed and returned
                either way.

        Returns:
            The computed ScanMetrics, or ``None`` if the timer was
            never started.
        """
        self.record_files(file_count)
        self.__exit__(None, None, None)
        result = self.get_metrics()
        if result:
            scan_complete(
                logger,
                directory=result.directory,
                extension=self.extension,
                filter_text=self.filter_text,
                files=result.file_count,
                depth=result.depth,
                duration_ms=result.duration_ms if metrics else None,
                errors=result.error_count,
                skipped=self.skipped,
                roots=result.root_count,
                trigger=self.trigger,
            )
        return result
