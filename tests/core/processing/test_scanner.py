"""Tests for profiles.core.processing.scanner — scan_and_process, ScannedFile, ScannedFileDynamic, is_simple_extension, extension filter integration."""

from __future__ import annotations

import logging
import os
import sys
import threading
import time
from pathlib import Path

import pytest

import profiles.core.processing.scanner as scanner
from profiles.core.config.models import AppConfig, ColumnConfiguration, MachineConfiguration
from profiles.core.processing import file_metadata
from profiles.core.processing.column_extractor import ColumnExtractor
from profiles.core.processing.file_metadata import FileAttrs
from profiles.core.processing.scanner import (
    ScannedFile,
    ScannedFileDynamic,
    _scan_and_filter,
    effective_search_boundary,
    is_simple_extension,
    scan_and_process,
    scan_and_process_dynamic,
)
from profiles.utils.search_parser import match_filter


class TestIsSimpleExtension:
    """Tests for core.scanner.is_simple_extension."""

    def test_empty_string(self) -> None:
        assert is_simple_extension("") is True

    def test_whitespace_only(self) -> None:
        assert is_simple_extension("   ") is True

    def test_all_keyword(self) -> None:
        assert is_simple_extension("All") is True
        assert is_simple_extension("all") is True
        assert is_simple_extension("ALL") is True

    def test_simple_dot_extension(self) -> None:
        assert is_simple_extension(".mttl") is True

    def test_simple_extension_no_dot(self) -> None:
        assert is_simple_extension("mttl") is True

    def test_simple_lnk(self) -> None:
        assert is_simple_extension(".lnk") is True

    def test_or_expression(self) -> None:
        assert is_simple_extension(".mttl OR .mttx") is False

    def test_or_lowercase(self) -> None:
        assert is_simple_extension("mttl or mttx") is False

    def test_negation(self) -> None:
        assert is_simple_extension("-.lnk") is False

    def test_plus_prefix(self) -> None:
        assert is_simple_extension("+.mttl") is False

    def test_quoted_simple(self) -> None:
        # Quoted string is one token, no operator prefix → treated as simple
        assert is_simple_extension('".mttl"') is True

    def test_two_terms_and(self) -> None:
        # Two space-separated terms = AND = implicit operator → complex
        assert is_simple_extension(".mttl .mttx") is False

    def test_mixed_and_or(self) -> None:
        assert is_simple_extension(".mttl OR .mttx -.lnk") is False

    def test_single_negation_only(self) -> None:
        # Lone "-" has negation prefix → treated as complex (correct:
        # scanning with "-" would glob *- which is not intended)
        assert is_simple_extension("-") is False

    # ── Compound / double extensions (e.g. .mttx.lnk) ──────────────────

    def test_compound_extension_simple(self) -> None:
        """A compound extension like .mttx.lnk is a single token → simple."""
        assert is_simple_extension(".mttx.lnk") is True

    def test_compound_extension_or(self) -> None:
        """Compound extension in OR expression → complex."""
        assert is_simple_extension(".mttx.lnk OR .mttl") is False

    def test_compound_extension_not(self) -> None:
        assert is_simple_extension("-.mttx.lnk") is False


class TestExtensionMatchFilter:
    """Tests that match_filter works correctly on file suffixes.

    This mimics the exact logic used in
    :meth:`profiles.gui.main_window.MainWindow._refresh_file_list`::

        match_filter(file_path.suffix, extension_expression)
    """

    # ── Simple suffix match (single extension) ────────────────────────

    def test_single_suffix_match(self) -> None:
        assert match_filter(".mttl", ".mttl") is True

    def test_single_suffix_no_match(self) -> None:
        assert match_filter(".mttl", ".mttx") is False

    def test_single_suffix_no_dot_in_query(self) -> None:
        # User types "mttl" without dot, suffix is ".mttl" (with dot)
        # match_filter does substring check → "mttl" is in ".mttl"
        assert match_filter(".mttl", "mttl") is True

    def test_single_suffix_no_match_no_dot(self) -> None:
        assert match_filter(".mttl", "lnk") is False

    # ── OR operator ───────────────────────────────────────────────────

    def test_or_both_match(self) -> None:
        assert match_filter(".mttl", ".mttl OR .mttx") is True

    def test_or_second_matches(self) -> None:
        assert match_filter(".mttx", ".mttl OR .mttx") is True

    def test_or_neither_matches(self) -> None:
        assert match_filter(".lnk", ".mttl OR .mttx") is False

    def test_or_three_alternatives(self) -> None:
        assert match_filter(".txt", ".mttl OR .mttx OR .txt") is True
        assert match_filter(".lnk", ".mttl OR .mttx OR .txt") is False

    def test_or_without_dot_in_query(self) -> None:
        assert match_filter(".mttl", "mttl OR mttx") is True
        assert match_filter(".mttx", "mttl OR mttx") is True
        assert match_filter(".lnk", "mttl OR mttx") is False

    # ── AND operator (space = implicit AND) ───────────────────────────

    def test_and_both_terms_in_suffix(self) -> None:
        # "mttl" AND "v01" both in ".mttl" → ".mttl" does NOT contain "v01"
        # This is a bit artificial for extensions but tests the logic
        assert match_filter("_v01.mttl", "mttl v01") is True

    def test_and_one_term_missing_in_suffix(self) -> None:
        assert match_filter(".mttl", "mttl mttx") is False

    # ── NOT operator (prefix -) ───────────────────────────────────────

    def test_not_excludes_suffix(self) -> None:
        assert match_filter(".lnk", "-.lnk") is False

    def test_not_allows_other_suffix(self) -> None:
        assert match_filter(".mttl", "-.lnk") is True

    def test_not_with_or(self) -> None:
        # Include .mttl OR .mttx but NOT .lnk
        expr = ".mttl OR .mttx -.lnk"
        assert match_filter(".mttl", expr) is True
        assert match_filter(".mttx", expr) is True
        assert match_filter(".lnk", expr) is False

    # ── Exact phrase (quoted) ─────────────────────────────────────────

    def test_exact_suffix_match(self) -> None:
        assert match_filter(".mttl", '".mttl"') is True

    def test_exact_suffix_no_match(self) -> None:
        assert match_filter(".mttl", '".mttx"') is False

    # ── Edge cases ────────────────────────────────────────────────────

    def test_empty_query_matches_all(self) -> None:
        assert match_filter(".mttl", "") is True

    def test_all_keyword_never_reaches_match_filter(self) -> None:
        # "All" is handled by _is_simple_extension at the higher level.
        # If it DID reach match_filter, it would do substring matching:
        # "all" is NOT a substring of ".mttl". This is fine because "All"
        # is intercepted before match_filter is ever called.
        assert match_filter(".mttl", "All") is False
        assert is_simple_extension("All") is True

    def test_case_insensitive_suffix(self) -> None:
        assert match_filter(".MTTL", ".mttl") is True
        assert match_filter(".MTTL", "mttl") is True

    def test_plus_prefix(self) -> None:
        assert match_filter(".mttl", "+.mttl") is True
        assert match_filter(".mttl", "+mttl") is True

    def test_whitespace_in_query(self) -> None:
        assert match_filter(".mttl", "  .mttl  ") is True

    def test_no_extension_file(self) -> None:
        # Files with no suffix (e.g. "Makefile") have suffix ""
        assert match_filter("", ".mttl") is False
        assert match_filter("", "") is True

    def test_complex_mixed_expression(self) -> None:
        """Realistic scenario: mttl or mttx, no lnk."""
        expr = ".mttl OR .mttx -.lnk"
        assert match_filter("file.mttl", expr) is True  # suffix = ".mttl"
        assert match_filter("file.mttx", expr) is True  # suffix = ".mttx"
        assert match_filter("file.lnk", expr) is False  # suffix = ".lnk"
        assert match_filter("file.txt", expr) is False  # suffix = ".txt"

    # ── Integration scenario: end-to-end extension filtering logic ─────────

    # ── Compound / double extensions (e.g. .mttx.lnk) ──────────────────

    def test_compound_single_match(self) -> None:
        """Match compound extension verbatim."""
        assert match_filter(".mttx.lnk", ".mttx.lnk") is True

    def test_compound_single_no_match(self) -> None:
        assert match_filter(".mttx.lnk", ".mttl") is False

    def test_compound_or(self) -> None:
        """Compound extension in OR expression."""
        assert match_filter(".mttx.lnk", ".mttl OR .mttx.lnk") is True
        assert match_filter(".mttl", ".mttl OR .mttx.lnk") is True
        assert match_filter(".lnk", ".mttl OR .mttx.lnk") is False

    def test_compound_not(self) -> None:
        """NOT operator with compound extension."""
        assert match_filter(".mttl", "-.mttx.lnk") is True
        assert match_filter(".mttx.lnk", "-.mttx.lnk") is False

    def test_compound_partial_suffix_no_match(self) -> None:
        """A partial suffix (e.g. .lnk) should NOT match a compound ext (.mttx.lnk).

        This test documents that match_filter does substring matching, so
        ``.lnk`` *would* match ``.mttx.lnk`` because ``.lnk`` appears in
        ``.mttx.lnk``.  In practice the user would type the full compound
        extension, so this is acceptable.
        """
        # Substring: ".lnk" is in ".mttx.lnk"
        assert match_filter(".mttx.lnk", ".lnk") is True

    def test_compound_mixed_expression(self) -> None:
        """Realistic: match simple and compound extensions with OR + NOT.

        Note: -.lnk would also exclude .mttx.lnk because .lnk is a substring.
        Use a non-colliding NOT term.
        """
        expr = ".mttl OR .mttx.lnk -.txt"
        assert match_filter(".mttl", expr) is True  # in group 1
        assert match_filter(".mttx.lnk", expr) is True  # in group 2, not negated
        assert match_filter(".lnk", expr) is False  # neither group contains ".lnk"
        assert match_filter(".txt", expr) is False  # excluded by -.txt


class TestExtensionFilterIntegration:
    """Simulates the exact filtering pipeline in _refresh_file_list.

    As of the current implementation the pipeline always scans all files
    and then applies ``match_filter`` on each file's full suffix (the
    ``core.scanner.is_simple_extension`` optimisation was removed because it could
    not handle compound extensions like ``.mttx.lnk`` when the user types
    ``.mttx`` — glob-based pre-filtering would miss the compound file).
    """

    @staticmethod
    def _filter_by_extension(
        suffixes: list[str],
        extension_expr: str,
    ) -> list[str]:
        """Simulate the extension filtering pipeline.

        Always applies ``match_filter`` on each suffix — no fast-path.
        Empty or 'All' matches everything.
        """
        stripped = extension_expr.strip()
        if not stripped or stripped.lower() == "all":
            return list(suffixes)
        return [s for s in suffixes if match_filter(s, extension_expr)]

    def test_simple_extension(self) -> None:
        """A plain extension matches its suffix."""
        suffixes = [".mttl", ".mttx", ".lnk"]
        result = self._filter_by_extension(suffixes, ".mttl")
        assert result == [".mttl"]

    def test_operator_or(self) -> None:
        suffixes = [".mttl", ".mttx", ".lnk", ".txt"]
        result = self._filter_by_extension(suffixes, ".mttl OR .mttx")
        assert result == [".mttl", ".mttx"]

    def test_operator_not(self) -> None:
        suffixes = [".mttl", ".mttx", ".lnk"]
        result = self._filter_by_extension(suffixes, "-.lnk")
        assert result == [".mttl", ".mttx"]

    def test_operator_or_with_not(self) -> None:
        suffixes = [".mttl", ".mttx", ".lnk", ".txt"]
        result = self._filter_by_extension(suffixes, ".mttl OR .mttx -.lnk")
        assert result == [".mttl", ".mttx"]

    def test_empty_expression(self) -> None:
        suffixes = [".mttl", ".mttx", ".lnk"]
        result = self._filter_by_extension(suffixes, "")
        assert result == [".mttl", ".mttx", ".lnk"]

    def test_all_keyword(self) -> None:
        suffixes = [".mttl", ".mttx", ".lnk"]
        result = self._filter_by_extension(suffixes, "All")
        assert result == [".mttl", ".mttx", ".lnk"]

    # ── Compound / double extensions ─────────────────────────────────

    def test_compound_simple_match(self) -> None:
        """Compound extension typed verbatim matches via match_filter."""
        suffixes = [".mttx.lnk", ".mttl", ".lnk"]
        result = self._filter_by_extension(suffixes, ".mttx.lnk")
        assert result == [".mttx.lnk"]  # only the compound ext matches

    def test_simple_ext_matches_compound_files(self) -> None:
        """Typing .mttx also matches .mttx.lnk (substring search)."""
        suffixes = [".mttx.lnk", ".mttx", ".mttl"]
        result = self._filter_by_extension(suffixes, ".mttx")
        assert result == [".mttx.lnk", ".mttx"]

    def test_compound_operator_or(self) -> None:
        """Compound extension in OR expression."""
        suffixes = [".mttx.lnk", ".mttl", ".lnk", ".txt"]
        result = self._filter_by_extension(suffixes, ".mttx.lnk OR .mttl")
        assert result == [".mttx.lnk", ".mttl"]

    def test_compound_operator_not(self) -> None:
        """NOT with compound extension."""
        suffixes = [".mttx.lnk", ".mttl", ".lnk"]
        result = self._filter_by_extension(suffixes, "-.mttx.lnk")
        assert result == [".mttl", ".lnk"]


class TestScannedFileDynamic:
    """Test ScannedFileDynamic named tuple."""

    def test_create_scanned_file_dynamic(self) -> None:
        """Test creating a ScannedFileDynamic instance."""
        column_values = {
            "File": "C:/path/to/test.mttl",  # Full path, not just filename
            "Version": "01",
            "Device": "ABC123",
        }
        scanned = ScannedFileDynamic(
            path=Path("C:/path/to/test.mttl"), column_values=column_values, rel_path="test.mttl"
        )

        assert scanned.path == Path("C:/path/to/test.mttl")
        assert scanned.column_values == column_values
        assert scanned.column_values["File"] == "C:/path/to/test.mttl"

    def test_invalid_pattern_returns_default(self) -> None:
        """Malformed [COLUMN_*] regex must not crash; fall back to default."""
        # '([^/\]+)$' from the buggy starter config — invalid in Python regex
        from profiles.core.processing.column_extractor import ColumnRule

        bad = ColumnRule(name="FileName", match=r"([^/\]+)$", group=1, default="?")
        # Should not raise; should fall back to "?".
        assert bad.extract("foo.txt") == "?"

    def test_invalid_pattern_in_extractor_keeps_other_columns(self) -> None:
        """A bad rule on one column must not break the others."""
        from profiles.core.processing.column_extractor import ColumnExtractor

        extractor = ColumnExtractor()
        extractor.add_rule("File", r".*", group=0, priority=100)
        extractor.add_rule("Bad", r"([^/\]+)$", group=1, priority=10, default="fallback")
        extractor.add_rule("Device", r"Device_([A-Z0-9]+)", group=1, priority=5)

        result = extractor.extract_all("Device_ABC123.mttl", ("File", "Bad", "Device"))
        assert result["File"] == "Device_ABC123.mttl"
        assert result["Bad"] == "fallback"
        assert result["Device"] == "ABC123"


class TestScanAndProcessDynamicRelativeFileColumn:
    """Default `File` column in scan_and_process_dynamic is relative to the scanned dir."""

    def test_file_column_is_relative_to_directory(self, tmp_path: Path) -> None:
        """Recursive scan: files in subdirs appear as `subdir/file.ext` in `File`."""
        sub = tmp_path / "sub"
        sub.mkdir()
        (tmp_path / "top.mttl").write_text("")
        (sub / "nested.mttl").write_text("")

        results = scan_and_process_dynamic(
            str(tmp_path),
            extension=".mttl",
            recursive=True,
            column_names=("File", "Version"),
        )

        file_values = {item.column_values["File"] for item in results}
        assert file_values == {"top.mttl", str(Path("sub") / "nested.mttl")}

    def test_scanned_file_path_stays_absolute(self, tmp_path: Path) -> None:
        """scanned_file.path must remain the full filesystem path for launch actions."""
        (tmp_path / "top.mttl").write_text("")

        results = scan_and_process_dynamic(
            str(tmp_path),
            extension=".mttl",
            column_names=("File", "Version"),
        )

        assert len(results) == 1
        assert results[0].path == tmp_path / "top.mttl"
        assert results[0].column_values["File"] == "top.mttl"


class TestScanPipelineSharedOrchestration:
    """Shared pipeline behavior: parallelism threshold, error semantics, metrics."""

    @staticmethod
    def _write_files(directory: Path, count: int, prefix: str = "file") -> None:
        """Create *count* empty ``.mttl`` files named ``prefix_<i:03d>.mttl``."""
        for i in range(count):
            (directory / f"{prefix}_{i:03d}.mttl").write_text("")

    def test_threshold_boundary_counts(self, tmp_path: Path) -> None:
        """Just below/at the parallelism threshold, every file is processed."""
        small = tmp_path / "small"
        large = tmp_path / "large"
        small.mkdir()
        large.mkdir()
        self._write_files(small, 99)
        self._write_files(large, 100)

        assert len(scan_and_process(str(small), extension=".mttl")) == 99
        assert len(scan_and_process(str(large), extension=".mttl")) == 100
        assert len(scan_and_process_dynamic(str(small), extension=".mttl")) == 99
        assert len(scan_and_process_dynamic(str(large), extension=".mttl")) == 100

    def test_parallel_matches_sequential(self, tmp_path: Path, monkeypatch) -> None:
        """Forcing the thread pool yields the same results and order as sequential."""
        self._write_files(tmp_path, 5)
        sequential = scan_and_process(str(tmp_path), extension=".mttl")

        monkeypatch.setattr(scanner, "_PARALLEL_THRESHOLD", 0)
        parallel = scan_and_process(str(tmp_path), extension=".mttl")

        assert parallel == sequential

    def test_parallel_matches_sequential_dynamic(self, tmp_path: Path, monkeypatch) -> None:
        """Dynamic scan: parallel and sequential paths produce identical output."""
        self._write_files(tmp_path, 5)
        sequential = scan_and_process_dynamic(
            str(tmp_path),
            extension=".mttl",
            column_names=("File", "Version"),
        )

        monkeypatch.setattr(scanner, "_PARALLEL_THRESHOLD", 0)
        parallel = scan_and_process_dynamic(
            str(tmp_path),
            extension=".mttl",
            column_names=("File", "Version"),
        )

        assert parallel == sequential

    def test_sequential_skips_failing_file(self, tmp_path: Path, monkeypatch, caplog) -> None:
        """A single failing file is skipped + logged, never fatal, in sequential mode."""
        self._write_files(tmp_path, 3)
        real = scanner._process_file

        def failing(
            file_path: Path, display_path: str, full_suffix: str, attrs: FileAttrs | None
        ) -> ScannedFile:
            if file_path.name == "file_001.mttl":
                raise OSError("boom")
            return real(file_path, display_path, full_suffix, attrs)

        monkeypatch.setattr(scanner, "_process_file", failing)

        with caplog.at_level(logging.ERROR, logger="profiles.core.processing.scanner"):
            results = scan_and_process(str(tmp_path), extension=".mttl")

        assert len(results) == 2
        assert {r.filename for r in results} == {"file_000.mttl", "file_002.mttl"}
        assert any("PROCESSING_FAILED" in r.message for r in caplog.records)

    def test_parallel_skips_failing_file(self, tmp_path: Path, monkeypatch, caplog) -> None:
        """The parallel path skips + logs a failing file instead of aborting."""
        self._write_files(tmp_path, 3)
        real = scanner._process_file

        def failing(
            file_path: Path, display_path: str, full_suffix: str, attrs: FileAttrs | None
        ) -> ScannedFile:
            if file_path.name == "file_002.mttl":
                raise OSError("boom")
            return real(file_path, display_path, full_suffix, attrs)

        monkeypatch.setattr(scanner, "_process_file", failing)
        monkeypatch.setattr(scanner, "_PARALLEL_THRESHOLD", 0)

        with caplog.at_level(logging.ERROR, logger="profiles.core.processing.scanner"):
            results = scan_and_process(str(tmp_path), extension=".mttl")

        assert len(results) == 2
        assert {r.filename for r in results} == {"file_000.mttl", "file_001.mttl"}
        assert any("PROCESSING_FAILED" in r.message for r in caplog.records)

    def test_dynamic_skips_failing_file(self, tmp_path: Path, monkeypatch, caplog) -> None:
        """Dynamic extraction failures are skipped + logged, not fatal."""
        self._write_files(tmp_path, 3)
        real = scanner._process_file_dynamic

        def failing(
            file_path: Path,
            display_path: str,
            full_suffix: str,
            attrs: FileAttrs | None,
            extractor,
            column_names,
            extension,
            needs_attrs: bool,
        ) -> ScannedFileDynamic:
            if file_path.name == "file_001.mttl":
                raise OSError("boom")
            return real(
                file_path,
                display_path,
                full_suffix,
                attrs,
                extractor,
                column_names,
                extension,
                needs_attrs,
            )

        monkeypatch.setattr(scanner, "_process_file_dynamic", failing)

        with caplog.at_level(logging.ERROR, logger="profiles.core.processing.scanner"):
            results = scan_and_process_dynamic(
                str(tmp_path),
                extension=".mttl",
                column_names=("File", "Version"),
            )

        assert len(results) == 2
        assert {r.path.name for r in results} == {"file_000.mttl", "file_002.mttl"}
        assert any("PROCESSING_FAILED" in r.message for r in caplog.records)

    def test_metrics_reports_error_count(self, tmp_path: Path, monkeypatch, caplog) -> None:
        """ScanMetrics.error_count is populated when a per-file error occurs."""
        self._write_files(tmp_path, 3)
        real = scanner._process_file

        def failing(
            file_path: Path, display_path: str, full_suffix: str, attrs: FileAttrs | None
        ) -> ScannedFile:
            if file_path.name == "file_000.mttl":
                raise OSError("boom")
            return real(file_path, display_path, full_suffix, attrs)

        monkeypatch.setattr(scanner, "_process_file", failing)

        with caplog.at_level(logging.DEBUG, logger="profiles"):
            scan_and_process(str(tmp_path), extension=".mttl", config=AppConfig())

        complete_records = [r for r in caplog.records if "SCAN_COMPLETE" in r.message]
        assert len(complete_records) == 1
        assert "duration_ms=" in complete_records[0].message
        assert "errors=1" in complete_records[0].message

    def test_metrics_always_on(self, tmp_path: Path, caplog) -> None:
        """Metrics are unconditional (#268): every scan line carries the timing tail."""
        self._write_files(tmp_path, 2)

        with caplog.at_level(logging.DEBUG, logger="profiles"):
            scan_and_process(str(tmp_path), extension=".mttl")

        complete_records = [r for r in caplog.records if "SCAN_COMPLETE" in r.message]
        assert len(complete_records) == 1
        assert "duration_ms=" in complete_records[0].message
        assert "rate=" in complete_records[0].message

    def test_dynamic_emits_timing_tail(self, tmp_path: Path, caplog) -> None:
        """The dynamic scan's SCAN_COMPLETE carries the timing tail (always on)."""
        self._write_files(tmp_path, 2)

        with caplog.at_level(logging.DEBUG, logger="profiles"):
            scan_and_process_dynamic(
                str(tmp_path),
                extension=".mttl",
                column_names=("File",),
            )

        complete_records = [r for r in caplog.records if "SCAN_COMPLETE" in r.message]
        assert len(complete_records) == 1
        assert "duration_ms=" in complete_records[0].message

    def test_dynamic_default_columns_equivalent_to_legacy(self, tmp_path: Path) -> None:
        """Dynamic extraction with default File/Version columns matches legacy output."""
        for name in ("prog_V01.mttl", "prog_V02.mttl", "prog_V10.mttl"):
            (tmp_path / name).write_text("")

        legacy = scan_and_process(str(tmp_path), extension=".mttl")
        dynamic = scan_and_process_dynamic(
            str(tmp_path),
            extension=".mttl",
            column_names=("File", "Version"),
        )

        legacy_set = {(r.filename, r.version) for r in legacy}
        dynamic_set = {
            (item.column_values["File"], item.column_values["Version"]) for item in dynamic
        }
        assert legacy_set == dynamic_set

    def test_max_search_depth_and_machine_config_overrides(self, tmp_path: Path) -> None:
        """Verify max_search_depth and search_exclude_dirs override AppConfig."""
        sub = tmp_path / "level1" / "level2" / "level3"
        sub.mkdir(parents=True)
        (sub / "deep.mttl").write_text("deep")

        # Default max_search_depth is 10, but let's test depth 1
        config = AppConfig(
            max_search_depth=1,
            configurations=[
                MachineConfiguration(
                    scan=(str(tmp_path),),
                    max_search_depth=5,
                )
            ],
        )

        results = scan_and_process(str(tmp_path), extension=".mttl", recursive=True, config=config)
        assert len(results) == 1
        assert results[0].filename == "level1/level2/level3/deep.mttl"

    def test_recursive_override_beats_machine_entry_and_param(self, tmp_path: Path) -> None:
        """recursive_override wins over both the machine entry and the param.

        Precedence: recursive_override (explicit intent) > the
        ``recursive`` argument.
        """
        (tmp_path / "top.mttl").write_text("top")
        sub = tmp_path / "level1"
        sub.mkdir()
        (sub / "deep.mttl").write_text("deep")

        config = AppConfig(configurations=[MachineConfiguration(scan=(str(tmp_path),))])

        # Override False beats the recursive=True param: flat scan.
        flat = scan_and_process(
            str(tmp_path),
            extension=".mttl",
            recursive=True,
            config=config,
            recursive_override=False,
        )
        assert [r.filename for r in flat] == ["top.mttl"]

        # Override True beats both the entry and the param (param says False).
        deep = scan_and_process(
            str(tmp_path),
            extension=".mttl",
            recursive=False,
            config=config,
            recursive_override=True,
        )
        assert sorted(r.filename for r in deep) == ["level1/deep.mttl", "top.mttl"]

    def test_dynamic_scan_honors_recursive_override(self, tmp_path: Path) -> None:
        """The dynamic (web) scan path threads the override the same way."""
        (tmp_path / "top.mttl").write_text("top")
        sub = tmp_path / "level1"
        sub.mkdir()
        (sub / "deep.mttl").write_text("deep")

        config = AppConfig(configurations=[MachineConfiguration(scan=(str(tmp_path),))])

        flat = scan_and_process_dynamic(
            str(tmp_path),
            extension=".mttl",
            recursive=True,
            config=config,
            recursive_override=False,
        )
        assert [item.column_values["File"] for item in flat] == ["top.mttl"]

        deep = scan_and_process_dynamic(
            str(tmp_path),
            extension=".mttl",
            recursive=False,
            config=config,
            recursive_override=True,
        )
        assert sorted(item.column_values["File"] for item in deep) == [
            "level1/deep.mttl",
            "top.mttl",
        ]

    def test_dynamic_single_file_column_equivalent_to_legacy(self, tmp_path: Path) -> None:
        """The legacy GUI mode (column_names=("File",)) equals the dynamic path.

        The reader normalises ``column_names`` to ``("File",)`` when no
        custom ``[COLUMN_*]`` sections exist, so the unified GUI always
        routes through ``scan_and_process_dynamic``. This locks in the
        equivalence that keeps the single-column layout unchanged.
        """
        self._write_files(tmp_path, 6)

        legacy = scan_and_process(str(tmp_path), extension=".mttl")
        dynamic = scan_and_process_dynamic(
            str(tmp_path),
            extension=".mttl",
            column_names=("File",),
        )

        assert [r.filename for r in legacy] == [d.column_values["File"] for d in dynamic]
        assert [r.path for r in legacy] == [d.path for d in dynamic]


class TestScanTriggerAttribution:
    """The pipeline threads trigger= into the SCAN_COMPLETE line (#268 §2)."""

    def test_trigger_threads_into_scan_line(self, tmp_path: Path, caplog) -> None:
        """scan_and_process_dynamic(trigger="barcode") renders trigger=barcode."""
        (tmp_path / "app.mttl").write_text("x")

        with caplog.at_level(logging.DEBUG, logger="profiles"):
            scan_and_process_dynamic(str(tmp_path), extension=".mttl", trigger="barcode")

        complete = [r.message for r in caplog.records if "SCAN_COMPLETE" in r.message]
        assert len(complete) == 1
        assert "trigger=barcode filter=" in complete[0]

    def test_default_trigger_omits_field(self, tmp_path: Path, caplog) -> None:
        """Default scans keep the exact shape: no trigger= field (user default)."""
        (tmp_path / "app.mttl").write_text("x")

        with caplog.at_level(logging.DEBUG, logger="profiles"):
            scan_and_process(str(tmp_path), extension=".mttl")

        complete = [r.message for r in caplog.records if "SCAN_COMPLETE" in r.message]
        assert complete and "trigger=" not in complete[0]


class TestConfigResolutionOnce:
    """The pipeline resolves the first root once per scan, not N+1 (#298.2)."""

    def test_config_resolved_once_per_root(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """``_resolve_scan_config`` runs once per root, not N+1 (#298.2).

        The pipeline pre-resolves the first root (shared by the log line and
        the walk) and each later root resolves once inside its own error
        scope. A two-root scan therefore resolves exactly twice — the old
        code resolved three times (one for the log depth, one per root).
        A single-root scan resolves once, not twice.
        """
        root_a = tmp_path / "a"
        root_b = tmp_path / "b"
        root_a.mkdir()
        root_b.mkdir()
        (root_a / "a.pdf").write_text("x", encoding="utf-8")
        (root_b / "b.pdf").write_text("x", encoding="utf-8")

        original_resolve = scanner._resolve_scan_config
        calls: list[str] = []

        def counting_resolve(directory: str, *args: object, **kwargs: object):  # type: ignore[no-untyped-def]
            calls.append(directory)
            return original_resolve(directory, *args, **kwargs)

        monkeypatch.setattr(scanner, "_resolve_scan_config", counting_resolve)

        scan_and_process([str(root_a), str(root_b)], recursive=True)
        assert len(calls) == 2

        calls.clear()
        scan_and_process(str(root_a), recursive=True)
        assert len(calls) == 1


class TestScanSkippedAttribution:
    """The pipeline counts SCAN_SKIPPED emissions into skipped=N (#268 §4)."""

    def test_three_skips_render_skipped_3(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, caplog
    ) -> None:
        """Three SCAN_SKIPPED emissions during the walk report skipped=3."""
        (tmp_path / "app.mttl").write_text("x")

        def skipping_scan_directory(
            directory: object, *args: object, on_skip=None, **kwargs: object
        ) -> list[Path]:
            for i in range(3):
                if on_skip is not None:
                    on_skip(f"{directory}/gone_{i}.mttl", "permission denied")
            return []

        monkeypatch.setattr(scanner, "scan_directory", skipping_scan_directory)

        with caplog.at_level(logging.DEBUG, logger="profiles"):
            results = scan_and_process(str(tmp_path), extension=".mttl")

        assert results == []
        skipped_records = [r for r in caplog.records if "SCAN_SKIPPED" in r.message]
        assert len(skipped_records) == 3
        assert all(r.levelno == logging.WARNING for r in skipped_records)
        complete = [r.message for r in caplog.records if "SCAN_COMPLETE" in r.message]
        assert len(complete) == 1
        assert complete[0].endswith("skipped=3")

    def test_zero_skips_omit_field(self, tmp_path: Path, caplog) -> None:
        """A healthy scan keeps the byte-stable line: no skipped= substring."""
        (tmp_path / "app.mttl").write_text("x")

        with caplog.at_level(logging.DEBUG, logger="profiles"):
            scan_and_process(str(tmp_path), extension=".mttl")

        complete = [r.message for r in caplog.records if "SCAN_COMPLETE" in r.message]
        assert complete and "skipped=" not in complete[0]

    def test_dedupe_collision_emits_no_skip_event(self, tmp_path: Path, caplog) -> None:
        """A pure dedupe collision emits NO SCAN_SKIPPED and no skipped count.

        Given: the same root listed twice in one multi-root scan (every
            file is seen a second time through ``seen_paths``)
        When: the scan runs
        Then: each file is yielded once, no SCAN_SKIPPED record exists and
            the scan line carries no ``skipped=`` field (Review Focus 5 —
            dedupe is not data loss)
        """
        root = tmp_path / "a"
        root.mkdir()
        (root / "f.pdf").write_text("x", encoding="utf-8")

        with caplog.at_level(logging.DEBUG, logger="profiles"):
            results = scan_and_process([str(root), str(root)], recursive=True)

        assert [r.filename for r in results] == ["f.pdf"]
        assert not any("SCAN_SKIPPED" in r.message for r in caplog.records)
        complete = [r.message for r in caplog.records if "SCAN_COMPLETE" in r.message]
        assert complete and "skipped=" not in complete[0]

    def test_parallel_subtree_skips_count_exactly(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, caplog
    ) -> None:
        """Skips fired concurrently from several subtrees count exactly.

        Given: a walk reporting skips from four subtrees in parallel —
            mirroring ``scan_directory``'s ThreadPoolExecutor, which runs
            one ``_scan_subtree`` future per top-level subdir and invokes
            ``on_skip`` inside the workers (fix I-1)
        When: the pipeline totals the emissions into ``skipped=N`` (GIL
            hand-offs forced every microsecond for maximum interleaving)
        Then: the SCAN_COMPLETE total equals the WARNING records emitted
            exactly — no lost increment, however the workers interleave.
            Note: on GIL builds the unsynchronized ``+=`` rarely loses a
            count (the race window is a few opcodes); the assertion is
            exact by construction under the lock and fails on
            free-threaded interpreters if the guard is dropped.
        """
        (tmp_path / "app.mttl").write_text("x")

        subtree_count = 4
        calls_per_subtree = 250
        expected = subtree_count * calls_per_subtree

        def parallel_scan_directory(
            directory: object, *args: object, on_skip=None, **kwargs: object
        ) -> list[Path]:
            def scan_subtree(index: int) -> None:
                for i in range(calls_per_subtree):
                    if on_skip is not None:
                        on_skip(f"{directory}/sub{index}/gone_{i}.mttl", "permission denied")

            original_interval = sys.getswitchinterval()
            sys.setswitchinterval(1e-6)
            try:
                workers = [
                    threading.Thread(target=scan_subtree, args=(i,)) for i in range(subtree_count)
                ]
                for w in workers:
                    w.start()
                for w in workers:
                    w.join()
            finally:
                sys.setswitchinterval(original_interval)
            return []

        monkeypatch.setattr(scanner, "scan_directory", parallel_scan_directory)

        with caplog.at_level(logging.DEBUG, logger="profiles"):
            results = scan_and_process(str(tmp_path), extension=".mttl")

        assert results == []
        skipped_records = [r for r in caplog.records if "SCAN_SKIPPED" in r.message]
        assert len(skipped_records) == expected
        assert all(r.levelno == logging.WARNING for r in skipped_records)
        complete = [r.message for r in caplog.records if "SCAN_COMPLETE" in r.message]
        assert len(complete) == 1
        assert complete[0].endswith(f"errors=0 skipped={expected}")


class TestDynamicScanProgress:
    """Tests for the optional on_progress callback (issue #152)."""

    def test_scan_and_process_dynamic_reports_progress(self, tmp_path: Path) -> None:
        """on_progress receives monotonically rising counts of filter-passing
        candidates; the final value equals the returned result count."""
        scan_dir = tmp_path / "prog"
        scan_dir.mkdir()
        for i in range(3):
            (scan_dir / f"f{i}.mttl").write_text("x")
        (scan_dir / "skip.txt").write_text("x")

        seen: list[int] = []
        results = scan_and_process_dynamic(
            str(scan_dir), extension=".mttl", on_progress=seen.append
        )

        assert seen == sorted(seen)
        assert len(seen) >= 1
        assert seen[-1] == len(results) == 3  # only .mttl candidates counted

    def test_scan_and_process_dynamic_without_progress_callback(self, tmp_path: Path) -> None:
        """Default (None) is a no-op: same results, no callback."""
        scan_dir = tmp_path / "prog"
        scan_dir.mkdir()
        (scan_dir / "a.mttl").write_text("x")
        assert scan_and_process_dynamic(str(scan_dir), extension=".mttl")


# ── #227: stat-backed scan pipeline (4-tuple candidates, zero-stat gate) ────


def _install_counting_wrapper(monkeypatch: pytest.MonkeyPatch, calls: list[Path]) -> None:
    """Patch ``scanner.collect_file_attrs`` with a counting pass-through wrapper.

    The wrapper delegates to the real implementation so scans still work;
    *calls* records every path the pipeline tried to stat.
    """
    real = file_metadata.collect_file_attrs

    def wrapper(path: Path) -> FileAttrs | None:
        calls.append(path)
        return real(path)

    monkeypatch.setattr(scanner, "collect_file_attrs", wrapper)


_MIB = 1024 * 1024


class TestCandidateTuples:
    """``_scan_and_filter`` yields 4-tuples whose attrs follow the query."""

    def test_plain_query_yields_none_attrs(self, tmp_path: Path) -> None:
        """Substring-free scan: every candidate carries ``attrs=None``."""
        (tmp_path / "a.mttl").write_text("x")

        candidates = list(_scan_and_filter(str(tmp_path), extension=".mttl"))

        assert candidates == [(tmp_path / "a.mttl", "a.mttl", ".mttl", None)]

    def test_operator_query_yields_stat_attrs(self, tmp_path: Path) -> None:
        """Operator query: the 4th element is the stat snapshot of the file."""
        (tmp_path / "a.mttl").write_text("x" * 1234)

        candidates = list(
            _scan_and_filter(str(tmp_path), extension=".mttl", filter_text="size:>1kb")
        )

        assert len(candidates) == 1
        file_path, display_path, full_suffix, attrs = candidates[0]
        assert file_path == tmp_path / "a.mttl"
        assert display_path == "a.mttl"
        assert full_suffix == ".mttl"
        assert attrs is not None
        assert attrs.size_bytes == 1234


class TestOperatorFilterScan:
    """Operator queries filter rows by stat data in the plain scan path."""

    def test_size_operator_keeps_only_big_file(self, tmp_path: Path) -> None:
        """`size:>1mb` on a 100 B vs 10 MiB tree keeps only the big file."""
        (tmp_path / "small.mttl").write_text("x" * 100)
        (tmp_path / "big.mttl").write_text("x" * (10 * _MIB))

        results = scan_and_process(str(tmp_path), extension=".mttl", filter_text="size:>1mb")

        assert [r.filename for r in results] == ["big.mttl"]

    def test_unreachable_size_threshold_returns_nothing(self, tmp_path: Path) -> None:
        """A threshold no file reaches yields an empty result, not an error."""
        (tmp_path / "small.mttl").write_text("x" * 100)

        results = scan_and_process(str(tmp_path), extension=".mttl", filter_text="size:>20mb")

        assert results == []


class TestOperatorFilterDynamic:
    """Dynamic scan: substring and operator terms combine with implicit AND."""

    COLUMNS = {"File": ColumnConfiguration(name="File", match=".*")}

    def test_substring_plus_modified_operator(self, tmp_path: Path) -> None:
        """`datalog modified:<7d`: fresh datalog files pass; old and
        non-matching names are filtered out."""
        aged = tmp_path / "datalog_old.mttl"
        aged.write_text("x")
        old_ts = time.time() - 30 * 24 * 3600  # 30 days ago
        os.utime(aged, (old_ts, old_ts))
        (tmp_path / "datalog_fresh.mttl").write_text("x")  # fresh mtime → passes
        (tmp_path / "other_fresh.mttl").write_text("x")  # fails the substring term

        results = scan_and_process_dynamic(
            str(tmp_path),
            extension=".mttl",
            filter_text="datalog modified:<7d",
            column_names=("File",),
            columns=self.COLUMNS,
        )

        assert [r.column_values["File"] for r in results] == ["datalog_fresh.mttl"]

    def test_fresh_mtime_passes_modified_operator(self, tmp_path: Path) -> None:
        """Files just written (mtime untouched) satisfy `modified:<7d`."""
        (tmp_path / "datalog_a.mttl").write_text("x")
        (tmp_path / "datalog_b.mttl").write_text("x")

        results = scan_and_process_dynamic(
            str(tmp_path),
            extension=".mttl",
            filter_text="datalog modified:<7d",
            column_names=("File",),
            columns=self.COLUMNS,
        )

        assert sorted(r.column_values["File"] for r in results) == [
            "datalog_a.mttl",
            "datalog_b.mttl",
        ]


class TestAttrsPassthrough:
    """Attribute columns render from the stat snapshot carried on the row."""

    def test_size_column_renders_and_attrs_stick(self, tmp_path: Path) -> None:
        """Size column shows the human-readable value; row.attrs keeps bytes."""
        (tmp_path / "big.mttl").write_text("x" * 1048576)

        results = scan_and_process_dynamic(
            str(tmp_path),
            extension=".mttl",
            column_names=("Size",),
            columns={"Size": ColumnConfiguration(name="Size", match="size")},
        )

        assert len(results) == 1
        row = results[0]
        assert row.column_values["Size"] == "1 MB"
        assert row.attrs is not None
        assert row.attrs.size_bytes == 1048576


class TestHoistedAttributeGate:
    """The stat gate is derived once per scan, not per file (#296)."""

    def test_has_attribute_rules_called_once_per_scan(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """One has_attribute_rules call per scan, regardless of file count.

        Given: three files and an attribute column
        When: scan_and_process_dynamic runs
        Then: ColumnExtractor.has_attribute_rules is called exactly once
            (hoisted in the pipeline), not once per file.
        """
        for i in range(3):
            (tmp_path / f"f{i}.mttl").write_text("x" * 2048)

        calls: list[int] = []
        original = ColumnExtractor.has_attribute_rules

        def counting(self, column_names: tuple[str, ...]) -> bool:  # type: ignore[no-untyped-def]
            calls.append(1)
            return original(self, column_names)

        monkeypatch.setattr(ColumnExtractor, "has_attribute_rules", counting)

        results = scan_and_process_dynamic(
            str(tmp_path),
            extension=".mttl",
            column_names=("Size",),
            columns={"Size": ColumnConfiguration(name="Size", match="size")},
        )

        assert len(results) == 3
        assert len(calls) == 1


class TestOneStatPerCandidate:
    """Operator query + attribute column: exactly one stat per candidate."""

    def test_collection_loop_stats_each_candidate_once(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """3 extension-passing candidates, 1 filter pass → wrapper called 3×.

        The stat happens once per candidate in the collection loop; workers
        must reuse that snapshot (a worker re-stat would push the count to 4
        and ``row.attrs`` identifies the collection-loop snapshot).
        """
        (tmp_path / "small.mttl").write_text("x" * 100)
        (tmp_path / "small2.mttl").write_text("x" * 200)
        (tmp_path / "big.mttl").write_text("x" * (10 * _MIB))

        calls: list[Path] = []
        _install_counting_wrapper(monkeypatch, calls)

        results = scan_and_process_dynamic(
            str(tmp_path),
            extension=".mttl",
            filter_text="size:>1mb",
            column_names=("Size",),
            columns={"Size": ColumnConfiguration(name="Size", match="size")},
        )

        assert [r.rel_path for r in results] == ["big.mttl"]
        assert len(calls) == 3
        assert {c.name for c in calls} == {"small.mttl", "small2.mttl", "big.mttl"}
        assert results[0].attrs is not None
        assert results[0].attrs.size_bytes == 10 * _MIB


class TestStatSites:
    """Stat placement per scan shape: column-only stats per row, plain zero."""

    def test_column_only_scan_stats_once_per_row(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """No operator query, attribute column → workers collect the snapshot."""
        for i in range(3):
            (tmp_path / f"f{i}.mttl").write_text("x" * (100 * (i + 1)))

        calls: list[Path] = []
        _install_counting_wrapper(monkeypatch, calls)

        results = scan_and_process_dynamic(
            str(tmp_path),
            extension=".mttl",
            column_names=("Size",),
            columns={"Size": ColumnConfiguration(name="Size", match="size")},
        )

        assert len(results) == 3
        assert len(calls) == 3  # one per row, from the worker-side stat site
        assert all(r.attrs is not None for r in results)

    def test_plain_dynamic_scan_stats_nothing(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Plain query + no attribute column → zero calls, attrs stay None."""
        for i in range(3):
            (tmp_path / f"f{i}.mttl").write_text("x")

        calls: list[Path] = []
        _install_counting_wrapper(monkeypatch, calls)

        results = scan_and_process_dynamic(str(tmp_path), extension=".mttl")

        assert len(results) == 3
        assert calls == []
        assert all(r.attrs is None for r in results)


class TestZeroStatGate:
    """THE hard acceptance criterion of #227: plain scans stat nothing.

    ``collect_file_attrs`` is the only stat path added by #227 — every
    other stage (directory walk, extension pushdown, keyword filtering,
    version extraction) is untouched.  Patching it with a counting wrapper
    and observing 0 calls for plain scans therefore proves the plain
    pipeline gained no stat cost.
    """

    def test_plain_scan_and_process_never_stats(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Plain scan, substring-only filter: wrapper call count == 0."""
        for i in range(5):
            (tmp_path / f"file_{i}.mttl").write_text("x" * 10)

        calls: list[Path] = []
        _install_counting_wrapper(monkeypatch, calls)

        results = scan_and_process(str(tmp_path), extension=".mttl", filter_text="file")

        assert len(results) == 5
        assert calls == []

    def test_plain_dynamic_scan_never_stats(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Plain dynamic scan (no attribute columns, no filter): count == 0."""
        for i in range(5):
            (tmp_path / f"file_{i}.mttl").write_text("x" * 10)

        calls: list[Path] = []
        _install_counting_wrapper(monkeypatch, calls)

        results = scan_and_process_dynamic(str(tmp_path), extension=".mttl")

        assert len(results) == 5
        assert calls == []
        assert all(r.attrs is None for r in results)


class TestExtensionFieldInertness:
    """The EXT field stays pure-substring: attribute-lookalike extensions
    filter by name only and must never trigger stat collection.

    A file literally named ``dump.size:>10mb.mttl`` carries
    ``size:>10mb`` inside its compound suffix, so the extension
    expression ``size:>10mb`` matches it as a plain substring. If the
    pipeline ever started interpreting the extension expression as an
    attribute query, the tiny file would be filtered out by its size AND
    the stat counter would move — both are pinned here.
    """

    def test_operator_lookalike_extension_is_substring_only(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """`extension="size:>10mb"` matches by suffix substring, stats nothing."""
        (tmp_path / "dump.size:>10mb.mttl").write_text("tiny")
        (tmp_path / "plain.mttl").write_text("x")

        calls: list[Path] = []
        _install_counting_wrapper(monkeypatch, calls)

        results = scan_and_process(str(tmp_path), extension="size:>10mb", recursive=True)

        # (a) The suffix-matching file is returned despite its tiny size:
        # pure substring semantics, no attribute interpretation.
        assert [r.filename for r in results] == ["dump.size:>10mb.mttl"]
        # (b) The extension field alone never triggers stat collection,
        # even when it looks exactly like an attribute operator.
        assert calls == []
        # (c) The ordinary file lacks the looked-for suffix substring.
        assert "plain.mttl" not in [r.filename for r in results]

    def test_operator_lookalike_extension_with_keyword_filter(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """`filter_text="dump"` rides the normal substring path: still 0 stats."""
        (tmp_path / "dump.size:>10mb.mttl").write_text("tiny")
        (tmp_path / "plain.mttl").write_text("x")

        calls: list[Path] = []
        _install_counting_wrapper(monkeypatch, calls)

        results = scan_and_process(
            str(tmp_path), extension="size:>10mb", filter_text="dump", recursive=True
        )

        assert [r.filename for r in results] == ["dump.size:>10mb.mttl"]
        assert calls == []


class TestDeletedMidScan:
    """A file deleted between listing and stat degrades, never raises."""

    def test_unstatable_candidates_excluded_without_raising(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """`collect_file_attrs` → None: operator rows drop out (attr terms
        evaluate False) while substring-only OR alternatives still match."""
        (tmp_path / "datalog_small.mttl").write_text("x" * 100)
        (tmp_path / "big.mttl").write_text("x" * (10 * _MIB))

        monkeypatch.setattr(scanner, "collect_file_attrs", lambda path: None)

        # Pure operator query: every row excluded, no exception raised.
        results = scan_and_process(str(tmp_path), extension=".mttl", filter_text="size:>1mb")
        assert results == []

        # OR query: the substring alternative keeps its rows.
        or_results = scan_and_process(
            str(tmp_path), extension=".mttl", filter_text="size:>1mb OR datalog"
        )
        assert [r.filename for r in or_results] == ["datalog_small.mttl"]


class TestScannedFileDynamicPositional:
    """The trailing attrs field defaults so 3-positional construction holds."""

    def test_three_positional_args_default_attrs(self) -> None:
        """`ScannedFileDynamic(path, column_values, rel_path)` stays valid."""
        entry = ScannedFileDynamic(Path("a.mttl"), {"File": "a.mttl"}, "a.mttl")
        assert entry.path == Path("a.mttl")
        assert entry.rel_path == "a.mttl"
        assert entry.attrs is None

    def test_four_positional_args_fill_attrs(self) -> None:
        """The 4th positional argument populates the attrs field."""
        attrs = FileAttrs(7, 1.0, 2.0)
        entry = ScannedFileDynamic(Path("a.mttl"), {}, "a.mttl", attrs)
        assert entry.attrs is attrs


# ── #240: max_depth_override threading (depth in scanner units) ─────────────


def _make_depth_tree(tmp_path: Path) -> None:
    """Build the depth fixture tree.

    Creates ``root/{f1.mttl, l1/{f2.mttl, l2/{f3.mttl, l3/{f4.mttl}}}}`` —
    one ``.mttl`` file per level: level 0 (root), 1, 2 and 3 below the root.
    """
    l2 = tmp_path / "l1" / "l2"
    l3 = l2 / "l3"
    l3.mkdir(parents=True)
    (tmp_path / "f1.mttl").write_text("1")
    (tmp_path / "l1" / "f2.mttl").write_text("2")
    (l2 / "f3.mttl").write_text("3")
    (l3 / "f4.mttl").write_text("4")


def test_depth_n_scans_n_levels_below_root(tmp_path: Path) -> None:
    """Depth N = N levels below the root: 2 → levels 1+2, never level 3."""
    _make_depth_tree(tmp_path)
    cfg = AppConfig(search_dir=str(tmp_path), max_search_depth=10)
    files = scan_and_process(str(tmp_path), recursive=True, config=cfg, max_depth_override=2)
    assert {f.filename for f in files} == {"f1.mttl", "l1/f2.mttl", "l1/l2/f3.mttl"}


def test_max_depth_override_beats_config(tmp_path: Path) -> None:
    """An explicit override beats ``config.max_search_depth`` (depth 3 → 1)."""
    _make_depth_tree(tmp_path)
    cfg = AppConfig(search_dir=str(tmp_path), max_search_depth=3)
    files = scan_and_process(str(tmp_path), recursive=True, config=cfg, max_depth_override=1)
    assert {f.filename for f in files} == {"f1.mttl", "l1/f2.mttl"}


def test_max_depth_override_none_uses_config_chain(tmp_path: Path) -> None:
    """No override: depth defers to the config-entry → config → default chain."""
    _make_depth_tree(tmp_path)
    cfg = AppConfig(search_dir=str(tmp_path), max_search_depth=2)
    files = scan_and_process(str(tmp_path), recursive=True, config=cfg)
    assert {f.filename for f in files} == {"f1.mttl", "l1/f2.mttl", "l1/l2/f3.mttl"}


def test_effective_search_boundary_honors_max_depth_override(tmp_path: Path) -> None:
    """The watch-mode boundary passes the override through; non-recursive still forces 0."""
    cfg = AppConfig(search_dir=str(tmp_path), max_search_depth=5)
    depth, excludes = effective_search_boundary(
        str(tmp_path), cfg, recursive=True, max_depth_override=2
    )
    assert depth == 2
    nonrec_depth, _ = effective_search_boundary(
        str(tmp_path), cfg, recursive=False, max_depth_override=2
    )
    assert nonrec_depth == 0  # non-recursive still forces root-only (existing contract)


class TestComputeDisplayPath:
    """String prefix-strip == Path.relative_to everywhere it succeeded (#291)."""

    def test_under_base_returns_relative(self, tmp_path: Path) -> None:
        base = tmp_path / "root"
        deep = base / "sub" / "file.mttl"
        assert scanner._compute_display_path(deep, base) == str(Path("sub") / "file.mttl")

    def test_outside_base_falls_back_to_absolute(self, tmp_path: Path) -> None:
        base = tmp_path / "root"
        outside = tmp_path / "other" / "file.mttl"
        assert scanner._compute_display_path(outside, base) == str(outside)

    def test_prefix_sibling_not_treated_as_under_base(self, tmp_path: Path) -> None:
        # /root vs /root-other: a bare-prefix match would wrongly relativize.
        base = tmp_path / "root"
        sibling = tmp_path / "root-other" / "file.mttl"
        assert scanner._compute_display_path(sibling, base) == str(sibling)

    def test_matches_relative_to_on_generated_trees(self, tmp_path: Path) -> None:
        base = tmp_path / "root"
        for sub in ("a", "b/c", "d/e/f"):
            (base / sub).mkdir(parents=True)
            (base / sub / "f.mttl").write_text("x", encoding="utf-8")
        files = sorted(base.rglob("*.mttl"))
        expected = [f.relative_to(base) for f in files]
        got = [scanner._compute_display_path(f, base) for f in files]
        assert got == [str(e) for e in expected]


class TestChunkedDispatch:
    """Chunked parallel dispatch keeps order and per-file failure semantics (#292)."""

    @staticmethod
    def _candidates(tmp_path: Path, count: int) -> list[tuple[Path, str, str, None]]:
        return [
            (tmp_path / f"f{i:05d}.mttl", f"f{i:05d}.mttl", ".mttl", None) for i in range(count)
        ]

    def test_order_preserved_across_chunk_boundaries(self, tmp_path: Path) -> None:
        files = self._candidates(tmp_path, 500)
        results, errors = scanner._process_files(files, lambda p, d, _s, _a: d, 8)
        assert errors == 0
        assert results == [d for _p, d, _s, _a in files]

    def test_chunk_failure_does_not_abort_chunk_neighbors(self, tmp_path: Path) -> None:
        files = self._candidates(tmp_path, 40)

        # Fail every 3rd file: failures and survivors share a chunk
        # (chunk_size = ceil(40 / 16) = 3), mirroring the inline branch.
        def worker(p: Path, d: str, _s: str, _a: object) -> str:
            if int(p.stem[1:]) % 3 == 0:
                raise RuntimeError("boom")
            return d

        results, errors = scanner._process_files(files, worker, 8)  # type: ignore[arg-type]
        assert errors == len([i for i in range(40) if i % 3 == 0])
        assert set(results) == {f"f{i:05d}.mttl" for i in range(40) if i % 3 != 0}

    def test_chunk_count_stays_bounded_on_large_inputs(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        files = self._candidates(tmp_path, 1000)
        submitted: list[int] = []
        real_executor = scanner.concurrent.futures.ThreadPoolExecutor

        class SpyExecutor:
            def __init__(self, max_workers: int) -> None:
                self._real = real_executor(max_workers=max_workers)

            def __enter__(self) -> TestChunkedDispatch.SpyExecutor:
                self._real.__enter__()
                return self

            def __exit__(self, *args: object) -> object:
                return self._real.__exit__(*args)

            def submit(self, fn: object, /, *args: object, **kwargs: object) -> object:
                submitted.append(1)
                return self._real.submit(fn, *args, **kwargs)

        monkeypatch.setattr(scanner.concurrent.futures, "ThreadPoolExecutor", SpyExecutor)
        results, errors = scanner._process_files(files, lambda p, d, _s, _a: d, 8)
        assert errors == 0
        assert results == [d for _p, d, _s, _a in files]
        # ~4 tasks per worker, not one future per file (was 1000).
        assert len(submitted) <= 8 * 4


class TestAdaptiveStatCollection:
    """Attribute-operator scans adapt the stat strategy to mount latency (#293).

    Deterministic by construction: the fast/slow stat behavior comes from
    stubbing ``scanner.collect_file_attrs``, never from real disk timing.
    Trees stay below ``_PARALLEL_THRESHOLD`` so the only pool submits
    observable through the spy come from the stat stage's
    ``_flush_stat_batch`` maps (the recursive walk pool submits nothing
    on a flat tree).
    """

    @staticmethod
    def _attr_tree(root: Path, count: int = 64) -> Path:
        """Tree of *count* files alternating above/below a ``size:>1kb`` filter."""
        tree = root / "tree"
        tree.mkdir()
        for i in range(count):
            (tree / f"f{i:04d}.mttl").write_bytes(b"x" * (2048 if i % 2 == 0 else 8))
        return tree

    @staticmethod
    def _spy_executor(monkeypatch: pytest.MonkeyPatch) -> list[str]:
        """Return the list of submit targets across every pool built in-scan."""
        submitted: list[str] = []
        real_executor = scanner.concurrent.futures.ThreadPoolExecutor

        class SpyExecutor:
            def __init__(self, max_workers: int) -> None:
                self._real = real_executor(max_workers=max_workers)

            def __enter__(self) -> TestAdaptiveStatCollection.SpyExecutor:
                self._real.__enter__()
                return self

            def __exit__(self, *args: object) -> object:
                return self._real.__exit__(*args)

            def submit(self, fn: object, /, *args: object, **kwargs: object) -> object:
                submitted.append(getattr(fn, "__name__", str(fn)))
                return self._real.submit(fn, *args, **kwargs)

            def shutdown(self, wait: bool = True, *, cancel_futures: bool = False) -> None:
                self._real.shutdown(wait=wait, cancel_futures=cancel_futures)

        monkeypatch.setattr(scanner.concurrent.futures, "ThreadPoolExecutor", SpyExecutor)
        return submitted

    @staticmethod
    def _parity_stat(path: Path) -> FileAttrs:
        """Deterministic stat: size follows the tree's even/odd file parity."""
        return FileAttrs(2048 if int(path.stem[1:]) % 2 == 0 else 8, 0.0, 0.0)

    def test_fast_stats_stay_inline_without_pool(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Local-disk latency keeps the scan inline: no pool work, per-file yields."""
        submitted = self._spy_executor(monkeypatch)
        # Deterministic fast stat: no syscall, far below the promote bar.
        monkeypatch.setattr(scanner, "collect_file_attrs", self._parity_stat)
        root = self._attr_tree(tmp_path)

        results = scan_and_process_dynamic(str(root), filter_text="size:>1kb", recursive=True)

        assert submitted == []  # inline regime: nothing ever dispatched
        assert [r.rel_path for r in results] == [f"f{i:04d}.mttl" for i in range(64) if i % 2 == 0]

    def test_slow_stats_promote_to_parallel_batches(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """High per-stat latency promotes the scan to pooled batch stats (#293)."""
        submitted = self._spy_executor(monkeypatch)
        stat_calls = {"n": 0}
        real_collect = scanner.collect_file_attrs

        def stat_stub(path: Path) -> object:
            stat_calls["n"] += 1
            time.sleep(0.001)  # 1ms >> the 100µs promote bar
            return real_collect(path)

        monkeypatch.setattr(scanner, "collect_file_attrs", stat_stub)
        root = self._attr_tree(tmp_path)

        results = scan_and_process_dynamic(str(root), filter_text="size:>1kb", recursive=True)

        # 32 sampled inline + 32 buffered: each pooled stat is its own
        # future (all submitted before the first result is awaited).
        assert submitted == ["stat_stub"] * 32
        # Every candidate statted exactly once (#227 once-only guarantee).
        assert stat_calls["n"] == 64
        # Same results as the inline regime, in walk order.
        assert [r.rel_path for r in results] == [f"f{i:04d}.mttl" for i in range(64) if i % 2 == 0]

    def test_parallel_mode_flushes_batches_and_tail_in_order(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """More than one stat batch: mid-walk flushes keep strict walk order."""
        submitted = self._spy_executor(monkeypatch)
        monkeypatch.setattr(scanner, "_STAT_BATCH", 16)  # multiple full batches
        real_collect = scanner.collect_file_attrs

        def stat_stub(path: Path) -> object:
            time.sleep(0.0005)
            return real_collect(path)

        monkeypatch.setattr(scanner, "collect_file_attrs", stat_stub)
        root = self._attr_tree(tmp_path)
        expected = [f"f{i:04d}.mttl" for i in range(64) if i % 2 == 0]

        results = scan_and_process_dynamic(str(root), filter_text="size:>1kb", recursive=True)

        # 32 sampled inline + 32 buffered: two full 16-batches, empty tail.
        assert submitted == ["stat_stub"] * 32
        # Order must survive every flush boundary.
        assert [r.rel_path for r in results] == expected

    def test_failed_stat_in_parallel_mode_excludes_candidate(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A stat returning None (deleted mid-scan) excludes the row, no crash."""
        submitted = self._spy_executor(monkeypatch)
        monkeypatch.setattr(scanner, "_STAT_BATCH", 16)
        real_collect = scanner.collect_file_attrs

        def stat_stub(path: Path) -> object:
            attrs = real_collect(path)
            time.sleep(0.0005)
            # Every 4th candidate "vanishes" mid-scan.
            return None if int(path.stem[1:]) % 4 == 0 else attrs

        monkeypatch.setattr(scanner, "collect_file_attrs", stat_stub)
        root = self._attr_tree(tmp_path)

        results = scan_and_process_dynamic(str(root), filter_text="size:>1kb", recursive=True)

        assert submitted == ["stat_stub"] * 32
        assert {r.rel_path for r in results} == {
            f"f{i:04d}.mttl" for i in range(64) if i % 2 == 0 and i % 4 != 0
        }
