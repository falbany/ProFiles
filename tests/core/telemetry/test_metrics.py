"""Tests for performance metrics functionality.

These tests verify that the metrics feature works correctly without
relying on log capture which can cause issues in some environments.
"""

from pathlib import Path

import pytest

from profiles.core.config.models import AppConfig
from profiles.core.processing.scanner import scan_and_process
from profiles.core.telemetry.metrics import ScanMetrics, ScanTimer


class TestScanTimer:
    """Tests for the ScanTimer context manager."""

    def test_timer_basic_functionality(self, tmp_path: Path) -> None:
        """Test basic timer start/stop and metrics collection."""
        # Create test file
        test_file = tmp_path / "test.txt"
        test_file.write_text("test content")

        # Use timer as context manager
        with ScanTimer(str(tmp_path), depth=1) as timer:
            # Simulate work
            files = list(tmp_path.iterdir())
            timer.record_files(len(files))

        # Verify metrics
        metrics = timer.get_metrics()
        assert metrics is not None
        assert metrics.directory == str(tmp_path)
        assert metrics.file_count == 1
        assert metrics.duration_ms >= 0
        assert metrics.depth == 1
        assert metrics.error_count == 0

    def test_timer_empty_directory(self, tmp_path: Path) -> None:
        """Test timer with no files."""
        with ScanTimer(str(tmp_path), depth=1) as timer:
            timer.record_files(0)

        metrics = timer.get_metrics()
        assert metrics is not None
        assert metrics.file_count == 0
        assert metrics.files_per_second == 0.0

    def test_timer_error_counting(self, tmp_path: Path) -> None:
        """Test that errors are tracked."""
        with ScanTimer(str(tmp_path), depth=1) as timer:
            timer.error_count = 3
            timer.record_files(10)

        metrics = timer.get_metrics()
        assert metrics is not None
        assert metrics.error_count == 3

    def test_timer_depth_value(self, tmp_path: Path) -> None:
        """Test that the depth value is recorded."""
        with ScanTimer(str(tmp_path), depth=10) as timer:
            timer.record_files(5)

        metrics = timer.get_metrics()
        assert metrics is not None
        assert metrics.depth == 10

    def test_timer_finish_logs_metrics(self, tmp_path: Path, caplog) -> None:  # noqa: ANN001
        """Test that finish() records count, stops timer, and logs."""
        import logging

        with caplog.at_level(logging.DEBUG, logger="profiles"):
            with ScanTimer(str(tmp_path), depth=1) as timer:
                pass

            metrics = timer.finish(7)

        # Returns computed metrics
        assert metrics is not None
        assert metrics.file_count == 7
        assert metrics.duration_ms >= 0
        # Emits exactly one SCAN_COMPLETE record (merged line, #268 §1);
        # the timing tail is present because metrics default to ON.
        scan_records = [r for r in caplog.records if "SCAN_COMPLETE" in r.message]
        assert len(scan_records) == 1
        assert "duration_ms=" in scan_records[0].message
        # SCAN_METRICS is gone — no companion DEBUG line, ever.
        assert not any("SCAN_METRICS" in r.message for r in caplog.records)

    def test_timer_finish_metrics_false_omits_timing_tail(
        self, tmp_path: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        """finish(metrics=False) still emits the scan line, without duration_ms/rate."""
        import logging

        with caplog.at_level(logging.DEBUG, logger="profiles"):
            with ScanTimer(str(tmp_path), depth=1) as timer:
                pass

            metrics = timer.finish(7, metrics=False)

        # The metrics object is still computed for the caller...
        assert metrics is not None
        assert metrics.duration_ms >= 0
        # ...but the emitted line carries no timing tail.
        scan_records = [r for r in caplog.records if "SCAN_COMPLETE" in r.message]
        assert len(scan_records) == 1
        assert "duration_ms=" not in scan_records[0].message
        assert "rate=" not in scan_records[0].message

    def test_metrics_to_dict(self) -> None:
        """Test metrics serialization to dictionary."""
        metrics = ScanMetrics(
            directory="/test/path",
            file_count=100,
            duration_ms=500.0,
            files_per_second=200.0,
            depth=10,
            error_count=0,
        )

        result = metrics.to_dict()
        assert isinstance(result, dict)
        assert result["directory"] == "/test/path"
        assert result["file_count"] == 100
        assert result["duration_ms"] == 500.0
        assert result["files_per_second"] == 200.0
        assert result["depth"] == 10
        assert result["error_count"] == 0


class TestScanTimerExtensionFilter:
    """ScanTimer threads the real extension/filter values into SCAN_COMPLETE."""

    def test_finish_logs_extension_and_filter(
        self, tmp_path: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        """finish() emits SCAN_COMPLETE carrying the extension and filter given."""
        import logging

        with caplog.at_level(logging.DEBUG, logger="profiles"):
            with ScanTimer(
                str(tmp_path), depth=1, extension=".mttl", filter_text="Tester"
            ) as timer:
                pass

            timer.finish(7)

        scan_lines = (r for r in caplog.records if "SCAN_COMPLETE" in r.message)
        assert any("ext=.mttl" in r.message for r in scan_lines)
        assert any("filter=Tester" in r.message for r in caplog.records)

    def test_finish_quotes_filter_with_space(
        self, tmp_path: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        """Filter values containing spaces are emitted quoted."""
        import logging

        with caplog.at_level(logging.DEBUG, logger="profiles"):
            with ScanTimer(
                str(tmp_path), depth=1, extension=".txt", filter_text="Mu Test"
            ) as timer:
                pass

            timer.finish(3)

        assert any('filter="Mu Test"' in r.message for r in caplog.records)

    def test_default_timer_keeps_wildcards(
        self, tmp_path: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        """A ScanTimer built without extension/filter keeps the legacy defaults."""
        import logging

        with caplog.at_level(logging.DEBUG, logger="profiles"):
            with ScanTimer(str(tmp_path), depth=1) as timer:
                pass

            timer.finish(2)

        scan_lines = [r.message for r in caplog.records if "SCAN_COMPLETE" in r.message]
        assert scan_lines and "ext=*" in scan_lines[0]
        assert 'filter=""' in scan_lines[0]


class TestScanTimerMultiRoot:
    """Multi-root timers attribute the whole root list, not the first folder (#257)."""

    def test_timer_accepts_root_list(self, tmp_path: Path) -> None:
        """A root-list timer keeps the first root as directory and counts the roots."""
        root_a = tmp_path / "a"
        root_b = tmp_path / "b"
        root_a.mkdir()
        root_b.mkdir()

        with ScanTimer([str(root_a), str(root_b)], depth=10) as timer:
            timer.record_files(3)

        metrics = timer.get_metrics()
        assert metrics is not None
        assert metrics.directory == str(root_a)
        assert metrics.root_count == 2

    def test_single_root_keeps_count_one(self, tmp_path: Path) -> None:
        """The plain string form still means exactly one root."""
        with ScanTimer(str(tmp_path), depth=1) as timer:
            timer.record_files(1)

        metrics = timer.get_metrics()
        assert metrics is not None
        assert metrics.directory == str(tmp_path)
        assert metrics.root_count == 1

    def test_finish_logs_roots_field(
        self, tmp_path: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        """A multi-root finish emits one SCAN_COMPLETE carrying roots=2."""
        import logging

        root_a = tmp_path / "a"
        root_b = tmp_path / "b"
        root_a.mkdir()
        root_b.mkdir()

        with caplog.at_level(logging.DEBUG, logger="profiles"):
            with ScanTimer([str(root_a), str(root_b)], depth=1) as timer:
                pass

            timer.finish(7)

        complete = [r.message for r in caplog.records if "SCAN_COMPLETE" in r.message]
        assert len(complete) == 1
        assert "roots=2" in complete[0]
        assert not any("SCAN_METRICS" in r.message for r in caplog.records)

    def test_single_root_finish_has_no_roots_field(
        self, tmp_path: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        """Single-root log lines keep today's exact shape (no roots= field)."""
        import logging

        with caplog.at_level(logging.DEBUG, logger="profiles"):
            with ScanTimer(str(tmp_path), depth=1) as timer:
                pass

            timer.finish(2)

        complete = [r.message for r in caplog.records if "SCAN_COMPLETE" in r.message]
        assert complete and "roots=" not in complete[0]

    def test_to_dict_root_count_visibility(self) -> None:
        """root_count appears in to_dict only for multi-root metrics."""
        single = ScanMetrics(
            directory="/one",
            file_count=1,
            duration_ms=1.0,
            files_per_second=1.0,
            depth=1,
        )
        multi = ScanMetrics(
            directory="/one",
            file_count=1,
            duration_ms=1.0,
            files_per_second=1.0,
            depth=1,
            root_count=3,
        )
        assert "root_count" not in single.to_dict()
        assert multi.to_dict()["root_count"] == 3


class TestScanTimerSkipped:
    """ScanTimer counts per-entry skips and reports skipped=N (#268 §4)."""

    def test_record_skip_counts_each_call(self, tmp_path: Path) -> None:
        """Each record_skip() bumps the skipped counter."""
        with ScanTimer(str(tmp_path), depth=1) as timer:
            timer.record_skip()
            timer.record_skip()
            timer.record_skip()

        assert timer.skipped == 3

    def test_skipped_defaults_to_zero(self, tmp_path: Path) -> None:
        """A timer that never recorded a skip reports skipped == 0."""
        with ScanTimer(str(tmp_path), depth=1) as timer:
            pass

        assert timer.skipped == 0

    def test_finish_reports_skipped_at_the_end(
        self, tmp_path: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        """finish() renders skipped=N at the very end of SCAN_COMPLETE, after errors=."""
        import logging

        with caplog.at_level(logging.DEBUG, logger="profiles"):
            with ScanTimer(str(tmp_path), depth=1) as timer:
                timer.record_skip()
                timer.record_skip()
                timer.record_skip()

            timer.finish(7)

        complete = [r.message for r in caplog.records if "SCAN_COMPLETE" in r.message]
        assert len(complete) == 1
        assert complete[0].endswith("errors=0 skipped=3")

    def test_finish_without_skips_omits_field(
        self, tmp_path: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        """Zero skips keep the line byte-stable: no skipped= substring."""
        import logging

        with caplog.at_level(logging.DEBUG, logger="profiles"):
            with ScanTimer(str(tmp_path), depth=1) as timer:
                pass

            timer.finish(2)

        complete = [r.message for r in caplog.records if "SCAN_COMPLETE" in r.message]
        assert complete and "skipped=" not in complete[0]

    def test_record_skip_exact_under_concurrent_calls(self, tmp_path: Path) -> None:
        """record_skip() loses no increment when called from worker threads.

        Given: scan_directory's parallel walk invokes the skip callback
            from ThreadPoolExecutor workers (one subtree per future)
        When: many threads bump the counter simultaneously (GIL hand-offs
            forced every microsecond for maximum interleaving)
        Then: every increment lands — skipped equals the calls made
            (fix I-1: the read-modify-write must be serialized or
            SCAN_COMPLETE under-reports the WARNING lines emitted).
            Note: on GIL builds the unsynchronized ``+=`` rarely loses a
            count (the race window is a few opcodes); the assertion is
            exact by construction under the lock and fails on
            free-threaded interpreters if the guard is dropped.
        """
        import sys
        import threading

        thread_count = 8
        calls_per_thread = 2000
        barrier = threading.Barrier(thread_count)

        def hammer(timer: ScanTimer) -> None:
            barrier.wait()
            for _ in range(calls_per_thread):
                timer.record_skip()

        with ScanTimer(str(tmp_path), depth=1) as timer:
            original_interval = sys.getswitchinterval()
            sys.setswitchinterval(1e-6)
            try:
                workers = [
                    threading.Thread(target=hammer, args=(timer,)) for _ in range(thread_count)
                ]
                for w in workers:
                    w.start()
                for w in workers:
                    w.join()
            finally:
                sys.setswitchinterval(original_interval)

        assert timer.skipped == thread_count * calls_per_thread


class TestScanExtensionFilterIntegration:
    """Scanner-level SCAN_COMPLETE carries the actual extension/filter text."""

    def test_scan_and_process_logs_real_filter(
        self, tmp_path: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        """scan_and_process with filter_text emits SCAN_COMPLETE with it."""
        import logging

        for i in range(3):
            (tmp_path / f"beta_{i}.txt").write_text(f"content {i}")
        (tmp_path / "alpha_skip.log").write_text("skipped")

        config = AppConfig(scan_metrics=True)
        with caplog.at_level(logging.DEBUG, logger="profiles"):
            results = scan_and_process(
                str(tmp_path),
                extension=".txt",
                filter_text="alpha",
                config=config,
            )

        assert len(results) == 0
        scan_lines = [r.message for r in caplog.records if "SCAN_COMPLETE" in r.message]
        assert scan_lines
        assert "ext=.txt" in ";".join(scan_lines)
        assert "filter=alpha" in ";".join(scan_lines)


class TestMultiRootScanAttribution:
    """A merged multi-root scan logs roots=N with dir=<first root> (#257)."""

    def test_multi_root_scan_logs_roots(
        self, tmp_path: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        """scan_and_process over two roots emits SCAN_COMPLETE with roots=2."""
        import logging

        root_a = tmp_path / "root_a"
        root_b = tmp_path / "root_b"
        root_a.mkdir()
        root_b.mkdir()
        (root_a / "a.txt").write_text("x")
        (root_b / "b.txt").write_text("x")

        config = AppConfig(scan_metrics=True)
        with caplog.at_level(logging.DEBUG, logger="profiles"):
            results = scan_and_process([str(root_a), str(root_b)], extension=".txt", config=config)

        assert len(results) == 2
        complete = [r.message for r in caplog.records if "SCAN_COMPLETE" in r.message]
        assert len(complete) == 1
        assert "roots=2" in complete[0]
        assert f"dir={tmp_path / 'root_a'}" in complete[0]

    def test_single_root_scan_stays_legacy(
        self, tmp_path: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        """A single-root scan's SCAN_COMPLETE carries no roots= field."""
        import logging

        (tmp_path / "a.txt").write_text("x")

        config = AppConfig(scan_metrics=True)
        with caplog.at_level(logging.DEBUG, logger="profiles"):
            results = scan_and_process(str(tmp_path), extension=".txt", config=config)

        assert len(results) == 1
        complete = [r.message for r in caplog.records if "SCAN_COMPLETE" in r.message]
        assert complete and "roots=" not in complete[0]


class TestScanMetricsIntegration:
    """Integration tests for metrics with scanner."""

    def test_scan_with_metrics_enabled(self, tmp_path: Path) -> None:
        """Test that scan works with metrics enabled."""
        for i in range(5):
            (tmp_path / f"test_{i}.txt").write_text(f"content {i}")

        config = AppConfig(scan_metrics=True)
        results = scan_and_process(str(tmp_path), extension=".txt", config=config)

        assert len(results) == 5

    def test_scan_with_metrics_disabled(self, tmp_path: Path) -> None:
        """Test that scan works with metrics disabled (default)."""
        for i in range(3):
            (tmp_path / f"test_{i}.txt").write_text(f"content {i}")

        config = AppConfig(scan_metrics=False)
        results = scan_and_process(str(tmp_path), extension=".txt", config=config)

        assert len(results) == 3

    def test_scan_without_config(self, tmp_path: Path) -> None:
        """Test that scan works without config (no metrics)."""
        for i in range(2):
            (tmp_path / f"test_{i}.txt").write_text(f"content {i}")

        results = scan_and_process(str(tmp_path), extension=".txt")

        assert len(results) == 2

    def test_scan_depth_with_metrics(self, tmp_path: Path) -> None:
        """Test scan with metrics at depth 10."""
        subdir = tmp_path / "subdir"
        subdir.mkdir()
        (tmp_path / "root.txt").write_text("root")
        (subdir / "nested.txt").write_text("nested")

        config = AppConfig(scan_metrics=True)
        results = scan_and_process(
            str(tmp_path),
            extension=".txt",
            recursive=True,
            config=config,
        )

        assert len(results) == 2

    def test_explicit_log_metrics_override(self, tmp_path: Path) -> None:
        """Test that explicit log_metrics=True overrides config."""
        for i in range(2):
            (tmp_path / f"test_{i}.txt").write_text(f"content {i}")

        # Config says False, but explicit param says True
        config = AppConfig(scan_metrics=False)
        results = scan_and_process(
            str(tmp_path),
            extension=".txt",
            config=config,
            log_metrics=True,
        )

        assert len(results) == 2


class TestConfigScanMetrics:
    """Tests for scan_metrics configuration."""

    def test_config_default_value(self) -> None:
        """Test that scan_metrics defaults to False."""
        config = AppConfig()
        assert config.scan_metrics is False

    def test_config_explicit_true(self) -> None:
        """Test explicit scan_metrics=True."""
        config = AppConfig(scan_metrics=True)
        assert config.scan_metrics is True

    def test_config_explicit_false(self) -> None:
        """Test explicit scan_metrics=False."""
        config = AppConfig(scan_metrics=False)
        assert config.scan_metrics is False

    def test_config_parsing_vrai(self, tmp_path: Path) -> None:
        """Test ConfigReader parses 'True' as True."""
        from profiles.core.config.reader import ConfigReader

        profiles_file = tmp_path / ".profiles"
        profiles_file.write_text("defaults:\n  scan_metrics: true\n")

        reader = ConfigReader(profiles_file)
        config = reader.load()

        assert config.scan_metrics is True

    def test_config_parsing_faux(self, tmp_path: Path) -> None:
        """Test ConfigReader parses 'False' as False."""
        from profiles.core.config.reader import ConfigReader

        profiles_file = tmp_path / ".profiles"
        profiles_file.write_text("defaults:\n  scan_metrics: false\n")

        reader = ConfigReader(profiles_file)
        config = reader.load()

        assert config.scan_metrics is False

    def test_config_parsing_true(self, tmp_path: Path) -> None:
        """Test ConfigReader parses 'True' as True."""
        from profiles.core.config.reader import ConfigReader

        profiles_file = tmp_path / ".profiles"
        profiles_file.write_text("defaults:\n  scan_metrics: true\n")

        reader = ConfigReader(profiles_file)
        config = reader.load()

        assert config.scan_metrics is True

    def test_config_parsing_false(self, tmp_path: Path) -> None:
        """Test ConfigReader parses 'false' as False."""
        from profiles.core.config.reader import ConfigReader

        profiles_file = tmp_path / ".profiles"
        profiles_file.write_text("defaults:\n  scan_metrics: false\n")

        reader = ConfigReader(profiles_file)
        config = reader.load()

        assert config.scan_metrics is False
