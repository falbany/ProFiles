"""Characterization + regression tests for dedupe gating — Task 6.

Pins: single roots never deduplicate; overlapping roots (``A`` and
``A/sub``) yield each file exactly once with the union count. These pass
on the current code (they are written BEFORE the `dedupe` change to
protect it).
"""

from __future__ import annotations

import os
import tempfile
from pathlib import Path

import pytest

from profiles.core.processing.scanner import _scan_and_filter, scan_and_process


class TestSingleRootNoDedupe:
    """A single root yields each nested file exactly once."""

    def test_nested_folders_each_file_once(self, tmp_path: Path) -> None:
        for rel in ("a.pdf", "one/b.pdf", "one/two/c.pdf", "one/two/d.pdf"):
            p = tmp_path / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text("x", encoding="utf-8")

        files = list(_scan_and_filter(str(tmp_path), recursive=True))

        rels = sorted(f.relative_to(tmp_path).as_posix() for f, _d, _s, _attrs in files)
        assert rels == ["a.pdf", "one/b.pdf", "one/two/c.pdf", "one/two/d.pdf"]

    def test_nested_folders_each_file_once_scan_and_process(self, tmp_path: Path) -> None:
        for rel in ("a.pdf", "one/b.pdf", "one/two/c.pdf"):
            p = tmp_path / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text("x", encoding="utf-8")

        results = scan_and_process(str(tmp_path), recursive=True)
        assert [r.filename for r in results] == ["a.pdf", "one/b.pdf", "one/two/c.pdf"]


def test_multi_root_display_paths_stay_relative_to_own_root(tmp_path: Path) -> None:
    """Each row's rel_path is relative to ITS OWN root (Review Focus 2 companion).

    Given: two disjoint roots holding one file each
    When: both roots are scanned in one merged pass
    Then: every row's display path stays relative to the root that
        produced it — a multi-root scan never leaks a sibling root's
        prefix into another root's rows (#255 group scans)
    """
    root_a = tmp_path / "root_a"
    root_b = tmp_path / "root_b"
    root_a.mkdir()
    root_b.mkdir()
    (root_a / "file1.lnk").write_text("x", encoding="utf-8")
    (root_b / "file2.lnk").write_text("x", encoding="utf-8")

    results = scan_and_process([str(root_a), str(root_b)], recursive=True)

    assert {r.rel_path for r in results} == {"file1.lnk", "file2.lnk"}


class TestOverlappingRootsDedupe:
    """``A`` and ``A/sub`` yield each file exactly once (union count)."""

    def test_overlapping_roots_yield_each_file_once(self, tmp_path: Path) -> None:
        root_a = tmp_path / "a"
        root_a.mkdir(parents=True)
        (root_a / "shared.pdf").write_text("x", encoding="utf-8")
        (root_a / "a_only.pdf").write_text("x", encoding="utf-8")
        (root_a / "sub").mkdir()
        (root_a / "sub" / "sub_only.pdf").write_text("x", encoding="utf-8")

        scan_a = scan_and_process(str(root_a), recursive=True)
        scan_sub = scan_and_process(str(root_a / "sub"), recursive=True)
        combined = scan_and_process([str(root_a), str(root_a / "sub")], recursive=True)

        rel = lambda r: Path(r.path).relative_to(tmp_path).as_posix()  # noqa: E731
        names_a = {rel(r) for r in scan_a}
        names_sub = {rel(r) for r in scan_sub}
        names_combined = [rel(r) for r in combined]

        # Each file appears exactly once; count equals the union of the two scans
        assert len(set(names_combined)) == len(names_combined)
        assert set(names_combined) == names_a | names_sub
        assert len(names_combined) == len(names_a | names_sub)


def _can_symlink() -> bool:
    """Best-effort probe: can this platform/user create a symlink here?"""
    try:
        probe = Path(tempfile.gettempdir()) / f"profiles_symlink_probe_{os.getpid()}"
        os.symlink(str(probe.parent), str(probe))
        probe.unlink()
        return True
    except OSError:
        return False


class TestRootAliasDedupe:
    """Root spellings that name the same tree collapse to one dedupe key (#298.1).

    The per-root canonical prefix rewrites every root to its resolved form,
    so overlapping/duplicate/``.``/``..``/symlink spellings of the same tree
    all yield each file exactly once — with no per-file ``resolve()``.
    """

    def test_dot_and_dotdot_roots_yield_each_file_once(self, tmp_path: Path) -> None:
        """``[root, root/., root/sub/..]`` spell the same tree three ways."""
        root = tmp_path / "a"
        root.mkdir()
        (root / "top.pdf").write_text("x", encoding="utf-8")
        (root / "sub").mkdir()
        (root / "sub" / "nested.pdf").write_text("x", encoding="utf-8")

        results = scan_and_process(
            [str(root), str(root / "."), str(root / "sub" / "..")], recursive=True
        )

        rel = lambda r: Path(r.path).relative_to(tmp_path).as_posix()  # noqa: E731
        names = [rel(r) for r in results]
        assert len(set(names)) == len(names)
        assert set(names) == {"a/top.pdf", "a/sub/nested.pdf"}

    def test_relative_dot_root_dedupes_against_subdir_and_abs_root(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """``"."`` dedupes against ``"sub"`` and the absolute cwd path (#298.1).

        ``Path(".")`` normalizes ``./sub/nested.pdf`` to ``sub/nested.pdf``
        (no leading ``./``), so the root prefix is empty and files must still
        attach to the canonical cwd prefix rather than keying by their
        relative path.
        """
        (tmp_path / "top.pdf").write_text("x", encoding="utf-8")
        (tmp_path / "sub").mkdir()
        (tmp_path / "sub" / "nested.pdf").write_text("x", encoding="utf-8")

        monkeypatch.chdir(tmp_path)

        rel_sub = scan_and_process([".", "sub"], recursive=True)
        assert sorted(Path(r.path).name for r in rel_sub) == ["nested.pdf", "top.pdf"]

        rel_abs = scan_and_process([".", str(tmp_path)], recursive=True)
        assert sorted(Path(r.path).name for r in rel_abs) == ["nested.pdf", "top.pdf"]

    @pytest.mark.skipif(not _can_symlink(), reason="no symlink support")
    def test_symlink_root_alias_yields_each_file_once(self, tmp_path: Path) -> None:
        """A symlink to a real root dedupes against the real root."""
        real = tmp_path / "real"
        real.mkdir()
        (real / "x.pdf").write_text("x", encoding="utf-8")
        (real / "y.pdf").write_text("x", encoding="utf-8")
        link = tmp_path / "link"
        os.symlink(str(real), str(link), target_is_directory=True)

        results = scan_and_process([str(real), str(link)], recursive=True)

        names = sorted(Path(r.path).name for r in results)
        assert names == ["x.pdf", "y.pdf"]
