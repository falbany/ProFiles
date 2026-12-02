"""Reusable scan-benchmark harness for ProFiles (A/B basis for perf work).

This dev tool (repo root — pytest never collects it, like its dev-script
sibling ``scripts/dev/probe_webview_camera.py``) formalizes the manual A/B
procedure used for #227's performance gate (see PR #235): it measures
``scan_and_process_dynamic`` throughput on a fixed tree, saves the numbers as
a machine-local JSON baseline, and compares future runs against it.

Scenarios (all run with ``recursive=True``):

1. ``plain``     — no filter, no columns: the zero-cost invariant. The
   ±10% regression gate applies to THIS scenario.
2. ``plain_multi_root`` — the same tree scanned twice (``.`` extra root):
   every second-root file is a dedupe collision, isolating the multi-root
   dedupe path (#298.1). Its rate denominator includes two walks; it is
   diagnostic, not gated.
3. ``substring`` — ``test`` keyword filter: the zero-stat substring path
   (the fast path that skips attribute collection entirely).
4. ``extension`` — ``.py`` extension filter: the name-filter pushdown
   inside the walk (``scan_directory``'s ``name_filter``).
5. ``operators`` — ``size:>100kb`` filter: the collection-loop stat path
   (latency-adaptive, #293). Rate semantics: matched-files per
   scan-second — the numerator is the files passing the filter (e.g.
   ~500 on the current repo tree), not the whole tree — so use its
   ``duration_ms`` for throughput comparisons; the ±10% gate applies to
   ``plain`` only. The threshold is deliberately low enough to match
   hundreds of files: a handful of matches made the rate numerator
   drift on any single file addition/removal and drowned the signal in
   tree churn.
6. ``operators_range`` — ``size:100kb..1mb`` range filter: two
   comparators per term, covering the pre-resolved bounds of #294.
7. ``columns_file`` — template-default column mirrors with only ``File``
   requested: the column-extraction machinery with zero stats. Its delta
   against ``columns`` is the stat-stage cost.
8. ``columns``   — template-default column mirrors with the attribute
   columns requested (``File``, ``Size``, ``Modified``): the worker-pool
   stat path. The workers stat only when a REQUESTED column is
   attribute-backed, so this scenario must ask for them (#295 — with
   only ``File`` requested it performed zero stats).
9. ``columns_all`` — every template-default column (``File``, ``Path``,
   ``FileName``, ``Size``, ``Modified``): regex extraction alongside the
   attribute columns.

Each scenario runs one discarded warm-up scan before its measured runs
(page cache and lazy imports), so ``--runs N`` performs N+1 scans per
scenario; the report counts only the N measured runs.

Baselines record each scenario's workload fingerprint (extension,
filter, requested columns and column rules). A changed definition is
reported as ``STALE-SCENARIO`` instead of compared — re-save the
baseline after editing a scenario.

Usage::

    uv run python benchmark.py                    # report on the repo tree
    uv run python benchmark.py --runs 5           # more measured runs
    uv run python benchmark.py --save             # write benchmark-baseline.json
    uv run python benchmark.py --compare          # vs baseline; exit 1 on regression
    uv run python benchmark.py --directory /path  # measure another tree
    uv run python benchmark.py --save --compare   # compare pre-run file, then save
    uv run python benchmark.py --quiet            # hide the per-scan SCAN_COMPLETE lines
    uv run python benchmark.py --no-color         # plain ASCII output (also auto when piped)

Baselines are machine-local (git-ignored): only compare numbers recorded on
the same machine, Python version and tree. Exit codes: 0 = pass/no regression,
1 = at least one REGRESSION verdict, 2 = baseline file missing or unreadable.
"""

from __future__ import annotations

import argparse
import json
import logging
import os
import platform
import statistics
import sys
import time
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Final

from profiles.core.config.models import ColumnConfiguration
from profiles.core.processing.scanner import ScannedFileDynamic, scan_and_process_dynamic

REPO_ROOT: Final[Path] = Path(__file__).resolve().parent
DEFAULT_BASELINE: Final[Path] = REPO_ROOT / "benchmark-baseline.json"
DEFAULT_RUNS: Final[int] = 5
REGRESSION_THRESHOLD: Final[float] = 0.10  # ±10% median rate

#: The only scenario the ±10% gate can fail: the zero-cost invariant.
#: Diagnostic scenarios still show their delta, but never fail the run —
#: their rates are workload-dependent (matched-file numerators, smaller
#: trees) and noisier than the plain walk.
GATED_SCENARIO: Final[str] = "plain"

#: Verdict values used in :class:`Comparison`.
VERDICT_PASS: Final[str] = "PASS"
VERDICT_REGRESSION: Final[str] = "REGRESSION"
VERDICT_DIAGNOSTIC: Final[str] = "DIAGNOSTIC"
VERDICT_STALE_TREE: Final[str] = "STALE-TREE"
VERDICT_STALE_SCENARIO: Final[str] = "STALE-SCENARIO"
VERDICT_NEW: Final[str] = "NEW"

#: Tree drift (relative difference in file count) above which a comparison is
#: flagged STALE-TREE — a warning, not a failure.
STALE_TREE_THRESHOLD: Final[float] = 0.01  # >1% difference

# ── Terminal styling ─────────────────────────────────────────────────────
#
# The report colors verdicts (PASS green, REGRESSION bold red, STALE-TREE
# yellow, NEW cyan) and draws light box rules. Styling degrades to plain
# ASCII unless stdout is a TTY — piped output (CI logs, grep, redirects)
# stays byte-clean — and honors the NO_COLOR convention and --no-color.

_RESET: Final[str] = "\033[0m"
_BOLD: Final[str] = "\033[1m"
_DIM: Final[str] = "\033[2m"
_GREEN: Final[str] = "\033[32m"
_YELLOW: Final[str] = "\033[33m"
_CYAN: Final[str] = "\033[36m"
_RED_BOLD: Final[str] = "\033[31;1m"

#: Verdict → ANSI codes. Verdict STRINGS stay uncolored-parseable; only the
#: rendering carries color, so grepping a piped report keeps working.
_VERDICT_CODES: Final[dict[str, tuple[str, ...]]] = {
    VERDICT_PASS: (_GREEN,),
    VERDICT_REGRESSION: (_RED_BOLD,),
    VERDICT_DIAGNOSTIC: (_YELLOW,),
    VERDICT_STALE_TREE: (_YELLOW,),
    VERDICT_STALE_SCENARIO: (_YELLOW,),
    VERDICT_NEW: (_CYAN,),
}

#: Cell rendered when a scenario matched no files: its rate numerator is 0,
#: so a bare "0.0" would read as a measurement, not an absence.
_NO_RATE_CELL: Final[str] = "—"


@dataclass(frozen=True)
class Style:
    """Terminal styling switch for the report renderers.

    Attributes:
        enabled: When False every ``paint``/``rule`` call returns its text
            unchanged — the plain-ASCII contract for pipes and CI logs.
    """

    enabled: bool = False

    def paint(self, text: str, *codes: str) -> str:
        """Wrap *text* in the ANSI *codes* (no-op unless enabled)."""
        if not self.enabled or not codes:
            return text
        return "".join(codes) + text + _RESET

    def verdict(self, verdict: str) -> str:
        """Paint *verdict* in its color (uncolored for unknown verdicts)."""
        return self.paint(verdict, *_VERDICT_CODES.get(verdict, ()))

    def rule(self, width: int) -> str:
        """A light box rule *width* characters wide (dimmed when enabled)."""
        return self.paint("─" * width, _DIM)

    def footnote(self, text: str) -> str:
        """A dimmed explanatory line under a table."""
        return self.paint(text, _DIM)


def auto_style(*, no_color: bool = False) -> Style:
    """Build the :class:`Style` for this run.

    Styling is on only when stdout is a terminal, ``--no-color`` was not
    passed and ``NO_COLOR`` is not set (the no-color.org convention).

    Args:
        no_color: The ``--no-color`` flag value.

    Returns:
        The effective :class:`Style`.
    """
    is_tty = hasattr(sys.stdout, "isatty") and sys.stdout.isatty()
    enabled = is_tty and not no_color and not os.environ.get("NO_COLOR")
    return Style(enabled=enabled)


def _render_table(
    headers: Sequence[str],
    rows: Sequence[Sequence[str]],
    style: Style,
    *,
    cell_style: Callable[[int, int, str], str] | None = None,
) -> str:
    """Render a two-space-gutter table with dynamic column widths.

    Widths are computed from the RAW cell text; padding is applied
    before painting, so ANSI escapes never skew the alignment. The last
    column is not padded (no trailing whitespace), and ``cell_style``
    may recolor an already-padded cell — it receives ``(row_index,
    column_index, padded_cell)`` and returns the rendered text.

    Args:
        headers: Column header texts.
        rows: Row cell texts (uncolored).
        style: Styling for the rules.
        cell_style: Optional per-cell painter over padded text.

    Returns:
        The multi-line table: rule, header, rule, rows, rule.
    """
    widths = [
        max(len(header), max((len(row[i]) for row in rows), default=0))
        for i, header in enumerate(headers)
    ]
    last = len(widths) - 1

    def _fmt(row_index: int, col_index: int, cell: str) -> str:
        padded = cell if col_index == last else cell.ljust(widths[col_index])
        if cell_style is not None:
            return cell_style(row_index, col_index, padded)
        return padded

    table_width = sum(widths) + 2 * last
    lines = [
        style.rule(table_width),
        "  ".join(
            header if index == last else header.ljust(width)
            for index, (header, width) in enumerate(zip(headers, widths, strict=True))
        ),
    ]
    lines.append(style.rule(table_width))
    lines.extend(
        "  ".join(_fmt(r, c, cell) for c, cell in enumerate(row)) for r, row in enumerate(rows)
    )
    lines.append(style.rule(table_width))
    return "\n".join(lines)


def _thousands(value: float, *, decimals: int = 1) -> str:
    """Format *value* with thousands separators and *decimals* places."""
    return f"{value:,.{decimals}f}"


def load_average() -> float | None:
    """Return the 1-minute load average, or ``None`` where unavailable.

    ``os.getloadavg`` exists on macOS/Unix but not on Windows, where the
    guard silently disables itself instead of failing the benchmark.
    """
    try:
        return float(os.getloadavg()[0])
    except (AttributeError, OSError):
        return None


def is_machine_under_load(load1: float | None, cores: int | None = None) -> bool:
    """Whether a 1-minute load average exceeds the machine's core count.

    A benchmark recorded while the load average is above the CPU count is
    contention evidence, not performance evidence — the ±10 % gate cannot
    resolve real regressions from scheduler noise under that condition
    (the guard exists because a spurious -10.1 % REGRESSION fired on an
    idle-code, loaded-machine tree during the #268 audit).

    Args:
        load1: The 1-minute load average, or ``None`` when unavailable.
        cores: Core count override; defaults to ``os.cpu_count()``.

    Returns:
        True only when *load1* is known and exceeds the core count.
    """
    if load1 is None:
        return False
    return load1 > (cores or os.cpu_count() or 1)


@dataclass(frozen=True)
class RunResult:
    """One measured scan run.

    Attributes:
        duration_ms: Wall-clock duration of the scan in milliseconds.
        rate: Throughput in files per second (files / seconds).
        files: Number of files returned by the scan.
    """

    duration_ms: float
    rate: float
    files: int


@dataclass(frozen=True)
class Scenario:
    """One benchmark workload definition.

    Attributes:
        name: Scenario name shown in reports and used as the baseline key.
        filter_text: Keyword filter expression (supports operators).
        columns: Column configurations, or ``None`` for none.
        column_names: Columns the scan renders (drives the worker-pool
            stat path — see :data:`SCENARIOS`, #295).
        extension: Extension filter expression passed to the scan.
        description: One-line explanation of what the scenario exercises,
            rendered in the report's ``tests`` column.
        extra_roots: Relative extra roots appended to the scanned directory
            (multi-root dedupe scenarios, #298.1); empty = single root.
    """

    name: str
    filter_text: str = ""
    columns: dict[str, ColumnConfiguration] | None = None
    column_names: tuple[str, ...] = ("File",)
    extension: str = "All"
    description: str = ""
    extra_roots: tuple[str, ...] = ()


def scenario_fingerprint(scenario: Scenario) -> dict[str, object]:
    """Return the workload definition a baseline rate depends on.

    Stored in the baseline so :func:`compare` can refuse to compare rates
    across changed workloads: a scenario that starts requesting attribute
    columns stats every file, and its rate legitimately drops. That is a
    workload change, not a regression (the stale-baseline trap that
    produced a false -55.9% on the ``columns`` scenario).

    The fingerprint is order-independent (column rules are sorted) and
    covers only parameters that change the scan work — display-only
    fields such as column width are excluded.

    Args:
        scenario: The scenario definition.

    Returns:
        A JSON-serializable description of the workload parameters.
    """
    columns = None
    if scenario.columns:
        columns = {
            name: {
                "match": config.match,
                "transform": config.transform,
                "priority": config.priority,
                "default": config.default,
            }
            for name, config in sorted(scenario.columns.items())
        }
    fingerprint: dict[str, object] = {
        "extension": scenario.extension,
        "filter_text": scenario.filter_text,
        "column_names": list(scenario.column_names),
        "columns": columns,
    }
    # extra_roots changes the scan work (a second walk), so it belongs in the
    # fingerprint — but only when set, so existing single-root scenario
    # fingerprints and local baselines stay valid (#298.1).
    if scenario.extra_roots:
        fingerprint["extra_roots"] = list(scenario.extra_roots)
    return fingerprint


@dataclass(frozen=True)
class ScenarioResult:
    """Aggregated result of one benchmark scenario.

    Attributes:
        name: Scenario name (``plain``, ``substring``, ``operators`` …).
        runs: The individual measured runs (warm-up excluded).
        median_rate: Median throughput in files per second.
        median_duration_ms: Median scan duration in milliseconds.
        files: File count shared by every measured run.
        fingerprint: Workload definition the rate was measured under, as
            returned by :func:`scenario_fingerprint`.
        description: One-line explanation of what the scenario exercises,
            rendered in the report's ``tests`` column.
    """

    name: str
    runs: tuple[RunResult, ...]
    median_rate: float
    median_duration_ms: float
    files: int
    fingerprint: dict[str, object]
    description: str = ""


@dataclass(frozen=True)
class Comparison:
    """Outcome of comparing a current scenario against a baseline.

    Attributes:
        scenario: Scenario name.
        base_rate: Baseline median rate (files/s); 0.0 for NEW scenarios.
        new_rate: Current median rate (files/s).
        delta_pct: Percentage change of the rate (negative = slower).
        verdict: ``PASS``, ``REGRESSION`` (gated scenario only),
            ``DIAGNOSTIC`` (below the gate on a non-gated scenario),
            ``STALE-TREE``, ``STALE-SCENARIO`` or ``NEW``.
    """

    scenario: str
    base_rate: float
    new_rate: float
    delta_pct: float
    verdict: str


def _template_default_columns() -> dict[str, ColumnConfiguration]:
    """Return the template-default column mirrors for the ``columns`` scenario.

    These mirror the ``[COLUMN_*]`` sections shipped by
    ``STARTER_CONFIG_TEMPLATE`` so the worker-pool stat path is exercised the
    way a default user configuration would.

    Returns:
        Column configurations keyed by column name.
    """
    return {
        "File": ColumnConfiguration(name="File", match=".*", transform="{group:0}", priority=100),
        "Path": ColumnConfiguration(name="Path", match="path", default="."),
        "FileName": ColumnConfiguration(name="FileName", match=r"([^/\\]+)$"),
        "Size": ColumnConfiguration(name="Size", match="size"),
        "Modified": ColumnConfiguration(name="Modified", match="modified"),
    }


#: Scenarios measured by :func:`run_all`, ordered by pipeline stage:
#: walk-only (``plain``, ``plain_multi_root``, ``extension``), zero-stat
#: filter (``substring``),
#: stat-backed filter (``operators``, ``operators_range``), then column
#: extraction with and without stats (``columns_file``, ``columns``,
#: ``columns_all``). ``column_names`` selects which configured columns
#: render — the worker pool stats only when a REQUESTED column is
#: attribute-backed, so the ``columns`` scenarios must ask for the
#: attribute columns (#295).
SCENARIOS: Final[tuple[Scenario, ...]] = (
    Scenario("plain", description="zero-cost walk: no filter, no columns"),
    Scenario(
        "plain_multi_root",
        extra_roots=(".",),
        description="multi-root dedupe: same tree twice",
    ),
    Scenario(
        "substring",
        filter_text="test",
        description="zero-stat substring filter fast path",
    ),
    Scenario(
        "extension",
        extension=".py",
        description="extension/name-filter pushdown in the walk",
    ),
    Scenario(
        "operators",
        filter_text="size:>100kb",
        description="single size comparator, one stat per candidate",
    ),
    Scenario(
        "operators_range",
        filter_text="size:100kb..1mb",
        description="range comparator: two bounds per term",
    ),
    Scenario(
        "columns_file",
        columns=_template_default_columns(),
        description="column extraction with zero stats",
    ),
    Scenario(
        "columns",
        columns=_template_default_columns(),
        column_names=("File", "Size", "Modified"),
        description="attribute columns: stat + Size/Modified",
    ),
    Scenario(
        "columns_all",
        columns=_template_default_columns(),
        column_names=("File", "Path", "FileName", "Size", "Modified"),
        description="all template columns: regex + attribute",
    ),
)


def _run_warmup(scan: Callable[[], list[ScannedFileDynamic]]) -> None:
    """Run one discarded warm-up scan with INFO scan lines suppressed.

    The warm-up stabilizes the page cache and lazy imports. Its
    ``SCAN_COMPLETE`` line would otherwise look like a measured run —
    ``--runs 1`` produced two indistinguishable lines per scenario — so
    the root level is raised to WARNING for its duration. Warnings and
    errors still surface; the level is always restored.

    Args:
        scan: Zero-argument callable performing one scan.
    """
    root = logging.getLogger()
    previous_level = root.level
    root.setLevel(max(previous_level, logging.WARNING))
    try:
        scan()
    finally:
        root.setLevel(previous_level)


def run_scenario(scenario: Scenario, directory: str, *, runs: int) -> ScenarioResult:
    """Run one benchmark scenario and aggregate the measured runs.

    One warm-up run is executed and discarded (page cache, lazy imports),
    then ``runs`` measured runs are timed with ``time.perf_counter()``.
    Each measured run emits the unconditional ``SCAN_COMPLETE`` INFO line
    carrying the ``duration_ms``/``rate`` timing tail (the metrics-gated
    fields, #268 §1); the warm-up's line is suppressed so one scenario
    logs exactly ``runs`` lines.

    Args:
        scenario: The workload definition to run.
        directory: Filesystem path to scan.
        runs: Number of measured runs (warm-up excluded).

    Returns:
        Aggregated :class:`ScenarioResult` with medians over the measured runs.

    Raises:
        ValueError: If the measured runs disagree on the file count, i.e. the
            tree changed mid-benchmark (results would not be comparable).
    """

    # Multi-root scenarios (#298.1) scan the directory plus its extra roots
    # (e.g. ``.`` = the same tree twice, so every second-root file is a
    # dedupe collision). Single-root scenarios pass the bare directory.
    directories: str | list[str] = directory
    if scenario.extra_roots:
        directories = [directory, *(os.path.join(directory, r) for r in scenario.extra_roots)]

    def _scan() -> list[ScannedFileDynamic]:
        """Run one scan with the fixed benchmark parameters for this scenario."""
        return scan_and_process_dynamic(
            directories,
            extension=scenario.extension,
            filter_text=scenario.filter_text,
            recursive=True,
            config=None,
            column_names=scenario.column_names,
            columns=scenario.columns,
        )

    # Warm-up run, discarded: stabilizes caches and lazy imports.
    _run_warmup(_scan)

    measured: list[RunResult] = []
    for _ in range(runs):
        start = time.perf_counter()
        results = _scan()
        duration_s = time.perf_counter() - start
        files = len(results)
        measured.append(
            RunResult(
                duration_ms=duration_s * 1000.0,
                rate=(files / duration_s) if duration_s > 0 else 0.0,
                files=files,
            )
        )

    file_counts = {run.files for run in measured}
    if len(file_counts) > 1:
        raise ValueError(
            f"Scenario {scenario.name!r}: unstable tree mid-benchmark — measured runs "
            f"reported different file counts: {sorted(file_counts)}"
        )

    return ScenarioResult(
        name=scenario.name,
        runs=tuple(measured),
        median_rate=statistics.median(run.rate for run in measured),
        median_duration_ms=statistics.median(run.duration_ms for run in measured),
        files=measured[0].files,
        fingerprint=scenario_fingerprint(scenario),
        description=scenario.description,
    )


def run_all(directory: str, runs: int = DEFAULT_RUNS) -> list[ScenarioResult]:
    """Run every scenario in :data:`SCENARIOS`.

    Args:
        directory: Filesystem path to scan.
        runs: Number of measured runs per scenario (warm-up excluded).

    Returns:
        One :class:`ScenarioResult` per scenario, in :data:`SCENARIOS` order.
    """
    return [run_scenario(scenario, directory, runs=runs) for scenario in SCENARIOS]


def format_report(
    results: Sequence[ScenarioResult],
    directory: str = "",
    load1: float | None = None,
    *,
    style: Style | None = None,
) -> str:
    """Format benchmark results as an aligned report table.

    Context block (directory, Python, UTC timestamp, load when known)
    above a table of medians per scenario, framed by light rules. The
    final ``tests`` column carries each scenario's one-line description.
    A scenario that matched no files renders its rate as an em dash — its
    numerator is the matched-file count, so the ``duration_ms`` column
    is the throughput signal there — with a dim footnote explaining it.

    Args:
        results: Results to render, in display order.
        directory: Scanned tree, shown in the context line (may be empty).
        load1: 1-minute load average, shown when known (None omits the
            line).
        style: Terminal styling; ``None`` renders plain ASCII (the
            piped-output contract).

    Returns:
        Multi-line report.
    """
    style = style or Style()
    timestamp = datetime.now(UTC).isoformat(timespec="seconds")
    context = [
        f"Directory : {directory or '(not recorded)'}",
        f"Python    : {platform.python_version()}",
        f"Timestamp : {timestamp} (UTC)",
    ]
    if load1 is not None:
        context.append(f"Load avg1 : {load1:.2f}")
    headers = ("scenario", "runs", "files", "median ms", "median files/s", "tests")
    rows = [
        (
            result.name,
            str(len(result.runs)),
            f"{result.files:,}",
            _thousands(result.median_duration_ms),
            _thousands(result.median_rate) if result.files else _NO_RATE_CELL,
            result.description,
        )
        for result in results
    ]

    lines = [
        style.paint("Scan benchmark", _BOLD),
        *context,
        _render_table(headers, rows, style),
    ]
    if any(result.files == 0 for result in results):
        lines.append(
            style.footnote(
                "— rate: the scenario matched no files; judge it by median ms "
                "(the rate numerator is matched files only)"
            )
        )
    return "\n".join(lines)


def format_comparisons(
    comparisons: Sequence[Comparison],
    threshold: float = REGRESSION_THRESHOLD,
    *,
    style: Style | None = None,
    origin: str = "",
) -> str:
    """Format baseline comparisons as an aligned table.

    Verdicts and their deltas are colored by outcome (PASS green,
    REGRESSION bold red, STALE-TREE yellow, NEW cyan). An *origin* line
    (dimmed) names what the numbers are being compared against — file,
    save time, Python and recorded load.

    Args:
        comparisons: Comparisons to render.
        threshold: Regression threshold shown in the footer (fraction).
        style: Terminal styling; ``None`` renders plain ASCII.
        origin: Baseline provenance line (may be empty).

    Returns:
        Multi-line table with scenario, baseline and current rates, delta
        percentage and verdict per scenario, gate footer included.
    """
    style = style or Style()
    headers = ("scenario", "base files/s", "new files/s", "delta", "verdict")
    rows = [
        (
            comp.scenario,
            _thousands(comp.base_rate) if comp.base_rate else _NO_RATE_CELL,
            _thousands(comp.new_rate) if comp.new_rate else _NO_RATE_CELL,
            f"{comp.delta_pct:+.1f}%",
            comp.verdict,
        )
        for comp in comparisons
    ]
    verdicts = [comp.verdict for comp in comparisons]

    def _paint_by_verdict(row_index: int, col_index: int, padded: str) -> str:
        # Delta and verdict columns carry the row's outcome color; the
        # numeric columns stay neutral.
        if col_index < 3:
            return padded
        return style.paint(padded, *_VERDICT_CODES.get(verdicts[row_index], ()))

    lines = [style.paint("Comparison vs baseline", _BOLD)]
    if origin:
        lines.append(style.footnote(origin))
    lines.append(_render_table(headers, rows, style, cell_style=_paint_by_verdict))
    lines.append(
        style.footnote(f"gate: ±{threshold:.0%} median rate (applies to the 'plain' scenario)")
    )
    if any(comp.verdict == VERDICT_DIAGNOSTIC for comp in comparisons):
        lines.append(
            style.footnote(
                "DIAGNOSTIC: below the gate on a non-gated scenario — review, "
                "but it does not fail the run"
            )
        )
    if any(comp.verdict == VERDICT_STALE_SCENARIO for comp in comparisons):
        lines.append(
            style.footnote(
                "STALE-SCENARIO: workload changed since the baseline — rates are "
                "not comparable; re-save the baseline"
            )
        )
    return "\n".join(lines)


def overall_verdict(comparisons: Sequence[Comparison], style: Style) -> str:
    """Render the one-line outcome the exit code encodes.

    Green check with the scenario count when nothing regressed; bold red
    cross naming the regressed scenarios otherwise. Diagnostic drift and
    stale scenario definitions (fingerprint mismatch) turn the line
    yellow and name the scenarios — neither fails the run: the former is
    outside the gate, the latter is not comparable and needs a re-save.
    Verdict strings stay greppable — the glyphs carry the at-a-glance
    reading only.

    Args:
        comparisons: Comparisons to summarize.
        style: Terminal styling.

    Returns:
        The summary line.
    """
    regressed = [comp.scenario for comp in comparisons if comp.verdict == VERDICT_REGRESSION]
    if regressed:
        return style.paint(
            f"✗ REGRESSION — {len(regressed)} scenario(s) below the gate: "
            f"{', '.join(regressed)} (exit 1)",
            _RED_BOLD,
        )
    stale = [comp.scenario for comp in comparisons if comp.verdict == VERDICT_STALE_SCENARIO]
    diagnostic = [comp.scenario for comp in comparisons if comp.verdict == VERDICT_DIAGNOSTIC]
    if stale or diagnostic:
        parts = [
            f"✓ PASS — {len(comparisons) - len(stale) - len(diagnostic)} "
            "scenario(s) within the gate"
        ]
        if diagnostic:
            parts.append(f"{len(diagnostic)} diagnostic drift: {', '.join(diagnostic)}")
        if stale:
            parts.append(
                f"{len(stale)} scenario definition(s) changed since the baseline: "
                f"{', '.join(stale)} — re-save the baseline"
            )
        return style.paint("; ".join(parts) + " (exit 0)", _YELLOW)
    return style.paint(f"✓ PASS — {len(comparisons)} scenario(s) within the gate (exit 0)", _GREEN)


def format_baseline_origin(baseline: dict[str, object], path: Path | str) -> str:
    """Describe what a comparison is measured against (dimmed origin line).

    Composes the baseline file name, save timestamp, Python version and
    recorded load — the fields that make a comparison trustworthy (the
    same-machine/same-Python contract). Missing optional fields are
    skipped; the file name is always shown.

    Args:
        baseline: Payload as returned by :func:`load_baseline`.
        path: Baseline file path the payload came from.

    Returns:
        The origin line text (uncolored; the caller paints it).
    """
    parts = [f"{Path(path).name} · saved {baseline.get('created_utc', '?')}"]
    python = baseline.get("python")
    if python:
        parts.append(f"py {python}")
    load = baseline.get("load_avg1")
    if isinstance(load, (int, float)):
        parts.append(f"load {load:.2f}")
    return " · ".join(parts)


def save_baseline(
    path: Path | str,
    results: Sequence[ScenarioResult],
    directory: str = "",
    load1: float | None = None,
) -> None:
    """Write benchmark results to a baseline JSON file.

    Args:
        path: Destination file path.
        results: Results to serialize.
        directory: Scanned tree recorded for context (may be empty).
        load1: 1-minute load average at save time, recorded so a loaded
            baseline is self-documenting (comparisons caution on it).

    Note:
        Baselines are machine-local; ``benchmark-baseline.json`` is
        git-ignored and must never be committed. Each scenario entry
        carries its workload fingerprint (see
        :func:`scenario_fingerprint`) so a later comparison can detect
        that the scenario definition changed.
    """
    payload: dict[str, object] = {
        "created_utc": datetime.now(UTC).isoformat(timespec="seconds"),
        "python": platform.python_version(),
        "directory": directory,
        "runs": len(results[0].runs) if results else 0,
        "load_avg1": load1,
        "scenarios": [
            {
                "name": result.name,
                "fingerprint": result.fingerprint,
                "median_rate": result.median_rate,
                "median_duration_ms": result.median_duration_ms,
                "files": result.files,
                "runs": [
                    {
                        "duration_ms": run.duration_ms,
                        "rate": run.rate,
                        "files": run.files,
                    }
                    for run in result.runs
                ],
            }
            for result in results
        ],
    }
    Path(path).write_text(json.dumps(payload, indent=2), encoding="utf-8")


def load_baseline(path: Path | str) -> dict[str, object]:
    """Load a baseline JSON file.

    Args:
        path: Baseline file path.

    Returns:
        Parsed baseline payload (see the module docstring for the schema).

    Raises:
        FileNotFoundError: If the file does not exist (``main`` turns this
            into a clean message and exit code 2).
        json.JSONDecodeError: If the file is not valid JSON.
    """
    return json.loads(Path(path).read_text(encoding="utf-8"))


def compare(
    results: Sequence[ScenarioResult],
    baseline: dict[str, object],
    threshold: float = REGRESSION_THRESHOLD,
) -> list[Comparison]:
    """Compare current results against a loaded baseline.

    For each scenario present in both: the rate delta is
    ``(new - base) / base * 100``. The verdict is ``STALE-SCENARIO``
    (warning, delta still shown) when the stored workload fingerprint
    differs from the current one — or when the baseline predates
    fingerprints — because the rates measure different work. Otherwise
    ``STALE-TREE`` (warning, delta still shown) when the baseline file
    count differs from the current one by more than 1% — the trees are
    not comparable. With a comparable baseline, the hard gate applies to
    :data:`GATED_SCENARIO` only: below ``-threshold * 100`` it is
    ``REGRESSION``; every other scenario is diagnostic and gets
    ``DIAGNOSTIC`` instead (delta shown, run still passes). Everything
    at/above the gate is ``PASS`` (improvements pass). Scenarios missing
    from the baseline get verdict ``NEW`` with ``base_rate = 0.0`` and
    ``delta_pct = 0.0``. Baseline-only scenarios are ignored.

    Args:
        results: Current benchmark results.
        baseline: Payload as returned by :func:`load_baseline`.
        threshold: Relative median-rate gate (fraction, e.g. 0.10).

    Returns:
        One :class:`Comparison` per current scenario, in result order.
    """
    raw_scenarios = baseline.get("scenarios", [])
    scenarios: list[object] = raw_scenarios if isinstance(raw_scenarios, list) else []
    baseline_scenarios = {
        entry["name"]: entry for entry in scenarios if isinstance(entry, dict) and "name" in entry
    }

    comparisons: list[Comparison] = []
    for result in results:
        entry = baseline_scenarios.get(result.name)
        if entry is None:
            comparisons.append(
                Comparison(
                    scenario=result.name,
                    base_rate=0.0,
                    new_rate=result.median_rate,
                    delta_pct=0.0,
                    verdict=VERDICT_NEW,
                )
            )
            continue

        base_rate = float(entry.get("median_rate", 0.0))
        base_files = int(entry.get("files", result.files))
        delta_pct = ((result.median_rate - base_rate) / base_rate * 100.0) if base_rate > 0 else 0.0

        # Fingerprint first: a changed workload makes both the rate and
        # the file count meaningless as regression evidence.
        below_gate = delta_pct < -threshold * 100.0
        if entry.get("fingerprint") != result.fingerprint:
            verdict = VERDICT_STALE_SCENARIO
        elif base_files > 0 and abs(result.files - base_files) / base_files > STALE_TREE_THRESHOLD:
            verdict = VERDICT_STALE_TREE
        elif not below_gate:
            verdict = VERDICT_PASS
        elif result.name == GATED_SCENARIO:
            verdict = VERDICT_REGRESSION
        else:
            verdict = VERDICT_DIAGNOSTIC

        comparisons.append(
            Comparison(
                scenario=result.name,
                base_rate=base_rate,
                new_rate=result.median_rate,
                delta_pct=delta_pct,
                verdict=verdict,
            )
        )
    return comparisons


def main(argv: Sequence[str] | None = None) -> int:
    """CLI entry point: run the benchmark, optionally save and compare.

    The benchmark always runs and its report is printed. ``--save`` adds a
    baseline write (path printed). ``--compare`` loads the baseline file,
    prints a comparison table with an overall verdict line and returns 1
    if any verdict is REGRESSION. Combining ``--save --compare`` compares
    against the pre-run file, then saves the fresh numbers. ``--quiet``
    keeps the per-scan SCAN_COMPLETE lines off the terminal (they still
    emit — the emission path stays exercised); ``--no-color`` forces the
    plain-ASCII rendering (also automatic when stdout is not a TTY).

    Args:
        argv: Command-line arguments (defaults to ``sys.argv[1:]``).

    Returns:
        Process exit code: 0 = ok, 1 = regression detected, 2 = baseline
        file missing or unreadable.
    """
    parser = argparse.ArgumentParser(
        description="ProFiles scan-benchmark harness (A/B basis for perf work).",
        epilog="Baselines are machine-local (benchmark-baseline.json is git-ignored).",
    )
    parser.add_argument(
        "--directory", default=str(REPO_ROOT), help="Tree to scan (default: repo root)."
    )
    parser.add_argument(
        "--runs",
        type=int,
        default=DEFAULT_RUNS,
        help=f"Measured runs per scenario, minimum 1 (default: {DEFAULT_RUNS}).",
    )
    parser.add_argument("--save", action="store_true", help="Save the results as the baseline.")
    parser.add_argument(
        "--compare", action="store_true", help="Compare against the saved baseline."
    )
    parser.add_argument(
        "--baseline",
        type=Path,
        default=DEFAULT_BASELINE,
        help="Baseline file path (default: benchmark-baseline.json).",
    )
    parser.add_argument(
        "--no-color", action="store_true", help="Plain ASCII output even on a terminal."
    )
    parser.add_argument(
        "--quiet",
        action="store_true",
        help="Hide the per-scan SCAN_COMPLETE log lines (they still emit).",
    )
    args = parser.parse_args(argv)

    style = auto_style(no_color=args.no_color)
    runs = max(1, args.runs)
    directory = str(Path(args.directory))
    load1 = load_average()
    if is_machine_under_load(load1):
        cores = os.cpu_count() or 1
        print(
            style.paint(
                f"WARNING: machine under load (1-min load {load1:.1f} > {cores} cores) — "
                "scan timings are unreliable; re-run when idle for a trustworthy verdict.",
                _YELLOW,
            ),
            file=sys.stderr,
        )

    # The scanner logger inherits the root WARNING level, so the
    # unconditional INFO SCAN_COMPLETE lines (with the duration/rate
    # tail) would be dropped before events.py ever emits them; raise
    # the root level so they actually print. --quiet drops it back to
    # WARNING for a clean table: the emission path is still exercised
    # (INFO records are built and gated, just not shown).
    log_level = logging.WARNING if args.quiet else logging.DEBUG
    logging.basicConfig(level=log_level, format="%(asctime)s - %(levelname)s - %(message)s")

    print(
        style.footnote(
            f"Scanning {directory} ({runs} measured run(s) per scenario, "
            "plus one discarded warm-up each)..."
        )
    )
    results = run_all(directory, runs)
    print(format_report(results, directory=directory, load1=load1, style=style))

    exit_code = 0
    if args.compare:
        try:
            baseline = load_baseline(args.baseline)
        except FileNotFoundError:
            print(f"Baseline file not found: {args.baseline}", file=sys.stderr)
            return 2
        except json.JSONDecodeError as exc:
            print(f"Baseline file is not valid JSON: {args.baseline} ({exc})", file=sys.stderr)
            return 2
        comparisons = compare(results, baseline)
        print(
            format_comparisons(
                comparisons,
                style=style,
                origin=format_baseline_origin(baseline, args.baseline),
            )
        )
        print(overall_verdict(comparisons, style))
        baseline_load = baseline.get("load_avg1")
        if is_machine_under_load(
            baseline_load if isinstance(baseline_load, (int, float)) else None
        ) or is_machine_under_load(load1):
            print(
                style.paint(
                    "NOTE: this benchmark and/or its baseline was recorded while the "
                    "machine was under load — treat the verdict as unreliable.",
                    _YELLOW,
                ),
                file=sys.stderr,
            )
        if any(comp.verdict == VERDICT_REGRESSION for comp in comparisons):
            exit_code = 1

    if args.save:
        save_baseline(args.baseline, results, directory=directory, load1=load1)
        print(f"Baseline saved: {args.baseline}")

    return exit_code


if __name__ == "__main__":
    sys.exit(main())
