"""Tests for the root ``benchmark.py`` scan-benchmark harness (dev tool, #227).

``benchmark.py`` lives at the repo root (its ``probe_webview_camera.py``
sibling lives at ``scripts/dev/probe_webview_camera.py``) and is not part of
the ``profiles`` package, so it is loaded by file path via ``importlib`` —
path setup never matters.
"""

from __future__ import annotations

import importlib.util
import logging
import sys
from pathlib import Path

import pytest

_BENCHMARK_PATH = Path(__file__).resolve().parents[1] / "benchmark.py"

_spec = importlib.util.spec_from_file_location("benchmark", _BENCHMARK_PATH)
assert _spec is not None and _spec.loader is not None
benchmark = importlib.util.module_from_spec(_spec)
sys.modules.setdefault("benchmark", benchmark)
_spec.loader.exec_module(benchmark)

#: Small files planted per subdirectory (4 subdirs × 10 files).
_SMALL_FILES_PER_DIR = 10
_SUBDIRS = 4
#: Files above the ``operators`` threshold and the ``operators_range``
#: ceiling (11 MiB each) — only ``operators`` matches them.
_BIG_FILES = 2
#: Files inside both the ``operators`` (>100 KiB) and ``operators_range``
#: (100 KiB..1 MiB) windows. Their ``test_*.py`` names make the
#: ``substring`` and ``extension`` scenarios match them too.
_MEDIUM_FILES = 3
_MEDIUM_SIZE = 200 * 1024
_TOTAL_FILES = _SUBDIRS * _SMALL_FILES_PER_DIR + _BIG_FILES + _MEDIUM_FILES
_BENCHMARK_RUNS = 2

#: Files each scenario must match on the planted tree, in ``SCENARIOS`` order.
_EXPECTED_FILES = {
    "plain": _TOTAL_FILES,
    "plain_multi_root": _TOTAL_FILES,
    "substring": _MEDIUM_FILES,
    "extension": _MEDIUM_FILES,
    "operators": _BIG_FILES + _MEDIUM_FILES,
    "operators_range": _MEDIUM_FILES,
    "columns_file": _TOTAL_FILES,
    "columns": _TOTAL_FILES,
    "columns_all": _TOTAL_FILES,
}


def _plant_tree(root: Path) -> None:
    """Plant a deterministic tree exercising every scenario's filter.

    - 40 tiny ``.txt`` files: match only the unfiltered/column scenarios.
    - 2 sparse 11 MiB ``.bin`` files: match ``operators`` (>100 KiB) but
      not ``operators_range`` (above its 1 MiB ceiling).
    - 3 medium ``test_*.py`` files at 200 KiB: match ``substring``,
      ``extension``, ``operators`` and ``operators_range``.
    """
    for dir_idx in range(_SUBDIRS):
        subdir = root / f"dir{dir_idx}"
        subdir.mkdir()
        for file_idx in range(_SMALL_FILES_PER_DIR):
            (subdir / f"file_{dir_idx}_{file_idx}.txt").write_text("x" * 64, encoding="utf-8")
    for big_idx in range(_BIG_FILES):
        with (root / f"big_{big_idx}.bin").open("wb") as fh:
            fh.seek(11 * 1024 * 1024 - 1)
            fh.write(b"\0")
    for medium_idx in range(_MEDIUM_FILES):
        (root / f"test_medium_{medium_idx}.py").write_bytes(b"x" * _MEDIUM_SIZE)


@pytest.fixture
def tree(tmp_path: Path) -> Path:
    """Temporary tree with a known file count for scan benchmarks."""
    _plant_tree(tmp_path)
    return tmp_path


def _run_benchmark(tree_path: Path) -> list[benchmark.ScenarioResult]:
    """Run all scenarios on ``tree_path`` with the fast test settings."""
    return benchmark.run_all(str(tree_path), runs=_BENCHMARK_RUNS)


def _save_and_load(results: list[benchmark.ScenarioResult], path: Path) -> dict[str, object]:
    """Save ``results`` as a baseline at ``path`` and load it back."""
    benchmark.save_baseline(path, results)
    return benchmark.load_baseline(path)


class TestRunAll:
    """Scenario coverage of ``run_all`` on a planted tree."""

    def test_run_all_reports_every_scenario_with_expected_counts(self, tree: Path) -> None:
        """Verify run_all returns every scenario with the right match count.

        Given: A tree of 45 files (40 tiny, 3 medium, 2 bigger than 10 MiB)
        When: run_all executes every scenario with 2 measured runs
        Then: The scenarios appear in definition order, each matches the
              files its filter selects, and every median is strictly positive
        """
        results = _run_benchmark(tree)

        assert [result.name for result in results] == list(_EXPECTED_FILES)
        assert [result.files for result in results] == list(_EXPECTED_FILES.values())
        assert all(len(result.runs) == _BENCHMARK_RUNS for result in results)
        assert all(result.median_rate > 0 for result in results)
        assert all(result.median_duration_ms > 0 for result in results)

    def test_results_carry_the_workload_fingerprint_and_description(self, tree: Path) -> None:
        """Verify each result records its definition for stale-baseline checks."""
        results = _run_benchmark(tree)

        for result, scenario in zip(results, benchmark.SCENARIOS, strict=True):
            assert result.description == scenario.description
            assert result.fingerprint == benchmark.scenario_fingerprint(scenario)


class TestBaselineRoundTrip:
    """Save → load → compare with untouched numbers."""

    def test_identical_run_compares_all_pass(self, tree: Path, tmp_path: Path) -> None:
        """Verify comparing a run against its own baseline passes everywhere.

        Given: Results from one run and the baseline saved from them
        When: The baseline is loaded and compared against the same results
        Then: Every verdict is PASS with a zero delta, the schema keys are
              intact, every scenario entry stores its fingerprint, and a
              main()-style compare exit would be 0 (no REGRESSION verdict)
        """
        results = _run_benchmark(tree)
        baseline = _save_and_load(results, tmp_path / "baseline.json")

        assert set(baseline) == {
            "created_utc",
            "python",
            "directory",
            "runs",
            "load_avg1",
            "scenarios",
        }
        entries = {entry["name"]: entry for entry in baseline["scenarios"]}
        for result in results:
            assert entries[result.name]["fingerprint"] == result.fingerprint

        comparisons = benchmark.compare(results, baseline)

        assert [comp.verdict for comp in comparisons] == ["PASS"] * len(benchmark.SCENARIOS)
        assert all(comp.delta_pct == pytest.approx(0.0) for comp in comparisons)
        assert not any(comp.verdict == "REGRESSION" for comp in comparisons)


class TestRegressionDetection:
    """Rate drop beyond the ±10% gate."""

    def test_ten_times_slower_baseline_flags_regression(self, tree: Path, tmp_path: Path) -> None:
        """Verify a doctored (×10 rate) baseline flags REGRESSION only there.

        Given: A baseline whose ``plain`` median_rate is inflated tenfold
        When: The same results are compared against it
        Then: ``plain`` is REGRESSION (−90% delta, below the −10% gate) while
              every diagnostic scenario stays PASS
        """
        results = _run_benchmark(tree)
        baseline = _save_and_load(results, tmp_path / "baseline.json")
        for entry in baseline["scenarios"]:
            if entry["name"] == "plain":
                entry["median_rate"] *= 10

        comparisons = benchmark.compare(results, baseline)
        by_name = {comp.scenario: comp for comp in comparisons}

        assert by_name["plain"].verdict == "REGRESSION"
        assert by_name["plain"].delta_pct == pytest.approx(-90.0)
        assert all(
            by_name[scenario.name].verdict == "PASS"
            for scenario in benchmark.SCENARIOS
            if scenario.name != benchmark.GATED_SCENARIO
        )


class TestGateScope:
    """Only the gated ``plain`` scenario can fail the run."""

    def test_slower_diagnostic_scenario_does_not_fail_run(self, tree: Path, tmp_path: Path) -> None:
        """Verify a below-gate diagnostic scenario reports DIAGNOSTIC, exit 0.

        Given: A baseline whose ``substring`` rate is inflated tenfold
        When: The same results are compared against it
        Then: ``substring`` is DIAGNOSTIC (delta still shown), no scenario is
              REGRESSION, and the summary keeps the exit-0 reading
        """
        results = _run_benchmark(tree)
        baseline = _save_and_load(results, tmp_path / "baseline.json")
        for entry in baseline["scenarios"]:
            if entry["name"] == "substring":
                entry["median_rate"] *= 10

        comparisons = benchmark.compare(results, baseline)
        by_name = {comp.scenario: comp for comp in comparisons}

        assert by_name["substring"].verdict == "DIAGNOSTIC"
        assert by_name["substring"].delta_pct == pytest.approx(-90.0)
        assert not any(comp.verdict == "REGRESSION" for comp in comparisons)

        summary = benchmark.overall_verdict(comparisons, benchmark.Style())
        assert "diagnostic drift" in summary
        assert "exit 0" in summary


class TestScenarioFingerprintGuard:
    """Rates are only compared when the workload definition is unchanged."""

    def test_changed_workload_flags_stale_scenario_not_regression(
        self, tree: Path, tmp_path: Path
    ) -> None:
        """Verify a changed scenario definition is not compared as a rate.

        Given: A baseline whose ``columns`` fingerprint requests fewer columns
        When: The same results are compared against it
        Then: ``columns`` is STALE-SCENARIO (never REGRESSION), the other
              scenarios still PASS, and the summary asks for a re-save
        """
        results = _run_benchmark(tree)
        baseline = _save_and_load(results, tmp_path / "baseline.json")
        for entry in baseline["scenarios"]:
            if entry["name"] == "columns":
                entry["fingerprint"] = {**entry["fingerprint"], "column_names": ["File"]}

        comparisons = benchmark.compare(results, baseline)
        by_name = {comp.scenario: comp for comp in comparisons}

        assert by_name["columns"].verdict == "STALE-SCENARIO"
        assert all(
            by_name[scenario.name].verdict == "PASS"
            for scenario in benchmark.SCENARIOS
            if scenario.name != "columns"
        )
        summary = benchmark.overall_verdict(comparisons, benchmark.Style())
        assert "re-save the baseline" in summary
        assert "exit 0" in summary

    def test_baseline_without_fingerprints_is_stale(self, tree: Path, tmp_path: Path) -> None:
        """Verify a baseline predating fingerprints cannot be compared.

        Given: A baseline whose scenario entries have no ``fingerprint`` key
        When: Results are compared against it
        Then: Every scenario is STALE-SCENARIO and nothing fails the run
        """
        results = _run_benchmark(tree)
        baseline = _save_and_load(results, tmp_path / "baseline.json")
        for entry in baseline["scenarios"]:
            entry.pop("fingerprint")

        comparisons = benchmark.compare(results, baseline)

        assert [comp.verdict for comp in comparisons] == ["STALE-SCENARIO"] * len(
            benchmark.SCENARIOS
        )
        assert not any(comp.verdict == "REGRESSION" for comp in comparisons)


class TestStaleTreeDetection:
    """File-count drift between baseline and current tree."""

    def test_file_count_drift_flags_stale_tree_but_keeps_delta(
        self, tree: Path, tmp_path: Path
    ) -> None:
        """Verify a >1% file-count drift yields STALE-TREE with the delta shown.

        Given: A baseline whose scenario file counts are drifted ~5% upward
               (at least +1 file) and whose ``plain`` rate is inflated by 50%
        When: The same results are compared against it
        Then: Every scenario is STALE-TREE (warning, not failure) instead of
              PASS/REGRESSION, and the rate delta is still computed (plain
              shows −33.3%, not a NaN)
        """
        results = _run_benchmark(tree)
        baseline = _save_and_load(results, tmp_path / "baseline.json")
        for entry in baseline["scenarios"]:
            entry["files"] += max(1, round(entry["files"] * 0.05))
            if entry["name"] == "plain":
                entry["median_rate"] *= 1.5

        comparisons = benchmark.compare(results, baseline)

        assert [comp.verdict for comp in comparisons] == ["STALE-TREE"] * len(benchmark.SCENARIOS)
        by_name = {comp.scenario: comp for comp in comparisons}
        assert by_name["plain"].delta_pct == pytest.approx(-100.0 / 3.0)
        assert by_name["operators"].delta_pct == pytest.approx(0.0)


class TestWarmup:
    """The discarded warm-up scan is invisible in the logs."""

    def test_warmup_suppresses_info_and_restores_level(
        self, caplog: pytest.LogCaptureFixture
    ) -> None:
        """Verify the warm-up's INFO line is dropped and the level restored.

        Given: The root logger at DEBUG (the benchmark's default)
        When: _run_warmup executes a scan that logs an INFO line
        Then: The scan ran, its line was not captured, and DEBUG is restored
        """
        caplog.set_level(logging.DEBUG)
        root = logging.getLogger()
        calls: list[int] = []

        def scan() -> None:
            logging.getLogger("profiles.benchmark_test").info("warm-up line")
            calls.append(1)

        benchmark._run_warmup(scan)

        assert calls == [1]
        assert root.level == logging.DEBUG
        assert "warm-up line" not in caplog.text

    def test_warmup_keeps_warnings(self, caplog: pytest.LogCaptureFixture) -> None:
        """Verify raising the level for the warm-up does not hide warnings."""
        caplog.set_level(logging.DEBUG)

        def scan() -> None:
            logging.getLogger("profiles.benchmark_test").warning("warm-up warning")

        benchmark._run_warmup(scan)

        assert "warm-up warning" in caplog.text


class TestLoadGuard:
    """Machine-load guard added after the spurious -10% gate fire (#268 audit)."""

    def test_default_runs_is_five(self) -> None:
        """Median-of-3 could not resolve a ±10% gate under laptop noise."""
        assert benchmark.DEFAULT_RUNS == 5

    def test_load_average_returns_number_or_none(self) -> None:
        """load_average() works here (macOS/Unix) or returns None on Windows."""
        load1 = benchmark.load_average()
        assert load1 is None or isinstance(load1, float)

    def test_machine_under_load_predicate(self) -> None:
        """None (unsupported platform) is never 'under load'; 1-min avg > cores is."""
        assert benchmark.is_machine_under_load(None, cores=10) is False
        assert benchmark.is_machine_under_load(3.0, cores=10) is False
        assert benchmark.is_machine_under_load(17.0, cores=10) is True

    def test_report_context_records_load(self, tree: Path) -> None:
        """The report context line shows the 1-minute load average when known."""
        results = _run_benchmark(tree)
        report = benchmark.format_report(results, directory="x", load1=17.09)
        assert "Load avg1 : 17.09" in report

        report_without = benchmark.format_report(results)
        assert "Load avg1" not in report_without

    def test_report_describes_each_scenario(self, tree: Path) -> None:
        """The report's ``tests`` column explains every scenario."""
        results = _run_benchmark(tree)
        report = benchmark.format_report(results)

        assert "tests" in report
        for scenario in benchmark.SCENARIOS:
            assert scenario.description in report

    def test_baseline_records_load_average(self, tree: Path, tmp_path: Path) -> None:
        """save_baseline(load1=...) round-trips so comparisons can caution."""
        results = _run_benchmark(tree)
        path = tmp_path / "baseline.json"
        benchmark.save_baseline(path, results, load1=3.25)
        baseline = benchmark.load_baseline(path)
        assert baseline["load_avg1"] == pytest.approx(3.25)

    def test_main_warns_when_machine_under_load(
        self, tree: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys
    ) -> None:
        """main() prints an unreliability warning when the 1-min load > cores."""
        monkeypatch.setattr(benchmark, "run_all", lambda *a, **k: [])
        monkeypatch.setattr(benchmark, "load_average", lambda: 17.09)
        monkeypatch.setattr(benchmark, "os", __import__("os"))
        monkeypatch.setattr(benchmark.os, "cpu_count", lambda: 10)

        exit_code = benchmark.main(["--directory", str(tree)])

        assert exit_code == 0
        err = capsys.readouterr().err
        assert "machine under load" in err
        assert "17.1" in err
