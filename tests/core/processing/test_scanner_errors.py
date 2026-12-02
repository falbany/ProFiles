"""Tests for per-directory scan failure scope — Task 3, Task 4.

Directory-level failures keep ``events.scan_failed`` (WARNING) while
per-entry walk skips surface via ``events.scan_skipped`` (WARNING since
#268 §4, counted into ``skipped=N`` on ``SCAN_COMPLETE``); a failure on
one root must not abort the other roots. Per-file resolve skips are gone
(#298.1): multi-root dedupe canonicalizes each root once, and a root whose
``resolve()`` fails falls back to ``abspath`` and is still scanned — it
never emits ``SCAN_SKIPPED``.
"""

from __future__ import annotations

import logging
from pathlib import Path

import pytest

import profiles.core.processing.scanner as scanner
from profiles.core.processing.scanner import is_simple_extension, scan_and_process


class TestScanFailureScope:
    """One failing root does not abort the remaining roots."""

    def test_second_root_failure_keeps_first_root(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
    ) -> None:
        root_a = tmp_path / "a"
        root_b = tmp_path / "b"
        for rel in ("a/f1.pdf", "b/f2.pdf"):
            p = tmp_path / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text("x", encoding="utf-8")

        real_scan_directory = scanner.scan_directory

        def flaky_scan_directory(directory: object, *args: object, **kwargs: object) -> list[Path]:
            if str(directory) == str(root_b):
                raise RuntimeError("boom: unreadable root")
            return real_scan_directory(directory, *args, **kwargs)

        monkeypatch.setattr(scanner, "scan_directory", flaky_scan_directory)

        with caplog.at_level(logging.DEBUG):
            results = scan_and_process([str(root_a), str(root_b)], recursive=True)

        assert [r.filename for r in results] == ["f1.pdf"]
        assert any("SCAN_FAILED" in rec.message for rec in caplog.records)

    def test_multi_root_dedupe_resolves_each_root_once(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
    ) -> None:
        """Multi-root dedupe resolves each root ONCE, not per file (#298.1).

        Given: the same root listed twice (dedupe on)
        When: the scan runs
        Then: ``Path.resolve`` is called once per root (two total — the
            canonical root and the first root's config resolution share
            the same root), every file is yielded exactly once, and no
            ``SCAN_SKIPPED`` is emitted (dedupe collisions are not skips).
        """
        root = tmp_path / "scan"
        root.mkdir()
        (root / "a.pdf").write_text("x", encoding="utf-8")
        (root / "b.pdf").write_text("x", encoding="utf-8")

        resolve_calls: list[str] = []
        original_resolve = Path.resolve

        def counting_resolve(self: Path, *args: object, **kwargs: object) -> Path:  # type: ignore[no-untyped-def]
            resolve_calls.append(str(self))
            return original_resolve(self)

        monkeypatch.setattr(Path, "resolve", counting_resolve)

        with caplog.at_level(logging.DEBUG):
            results = scan_and_process([str(root), str(root)], recursive=True)

        # Two files, each yielded exactly once (dedupe collapses the second root).
        assert [r.filename for r in results] == ["a.pdf", "b.pdf"]
        # One resolve per root entry — exactly two for [root, root] (config is
        # None, so no extra resolution) — and the per-file resolve walk is gone.
        # The old code resolved every candidate file (>= 2 for two files), on
        # top of the roots, so this pins the constant-per-root contract.
        assert len(resolve_calls) == 2
        # No per-file resolve skip.
        assert not any("SCAN_SKIPPED" in rec.message for rec in caplog.records)

    def test_root_resolve_failure_falls_back_and_scans(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
    ) -> None:
        """A root whose ``resolve()`` fails falls back to ``abspath`` and still scans.

        Given: two identical roots (dedupe on), ``Path.resolve`` raising for
            the root
        When: the scan runs
        Then: every file is still yielded (dedupe falls back to the absolute
            path, so the two roots still collapse) and no ``SCAN_SKIPPED`` is
            emitted — a root resolve failure is not a skip (#298.1).
        """
        root = tmp_path / "scan"
        root.mkdir()
        (root / "a.pdf").write_text("x", encoding="utf-8")
        (root / "b.pdf").write_text("x", encoding="utf-8")

        def raising_resolve(self: Path, *args: object, **kwargs: object) -> Path:  # type: ignore[no-untyped-def]
            raise OSError("cannot resolve root")

        monkeypatch.setattr(Path, "resolve", raising_resolve)

        with caplog.at_level(logging.DEBUG):
            results = scan_and_process([str(root), str(root)], recursive=True)

        assert sorted(r.filename for r in results) == ["a.pdf", "b.pdf"]
        # The unresolvable root is still scanned (abspath fallback) and a
        # dedupe collision is never a skip.
        assert not any("SCAN_SKIPPED" in rec.message for rec in caplog.records)


class TestSimpleExtensionGuard:
    """Guard the module surface touched by Task 3 (unchanged behavior)."""

    def test_is_simple_extension(self) -> None:
        assert is_simple_extension("pdf") is True
