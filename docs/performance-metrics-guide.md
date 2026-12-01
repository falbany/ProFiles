# Performance Metrics Guide

> 🏠 **[Documentation Home](./README.md)** | 
> ⚙️ **[Configuration](./configuration-profile.en.md)** | 
> 🔧 **[Hooks](./hooks-guide.en.md)** | 
> 📊 **[Dynamic Columns](./columns-guide.en.md)**

---

## 📊 Overview

ProFiles includes built-in performance monitoring for file scanning operations. When enabled, the application logs detailed metrics about each scan, helping you:

- **Monitor scan performance** over time
- **Identify bottlenecks** in large directory trees
- **Optimize configuration** (exclusions, recursive settings)
- **Track throughput** (files/second) for capacity planning

---

## 🔧 Enabling Performance Metrics

### Via Configuration File

Add the `scan_metrics` setting to your `defaults` section:

```yaml
defaults:
  scan_metrics: true
```

**Available values**:
- `true` (or `yes`, `1`, `on`) - Append `duration_ms` and `rate` metrics to each `SCAN_COMPLETE` log line (and emit `SLOW_SCAN` at WARNING if a scan exceeds 5 s)
- `false` (or `no`, `0`, `off`) - Emit `SCAN_COMPLETE` without timing metrics (default)

> **Note**: `SCAN_COMPLETE` (including `duration_ms` and `rate` when `scan_metrics: true`) is logged at **INFO** level — visible at the default verbosity (`verbose: INFO`). See [Log File Format](./operations/log-format.md) for the full event grammar.

### Via Code (Programmatic API)

When using ProFiles programmatically:

```python
from profiles.core.config.models import AppConfig
from profiles.core.processing.scanner import scan_and_process

# Create config with metrics enabled
config = AppConfig(
    search_dir="/path/to/scan",
    scan_metrics=True,  # Enable metrics
    verbose="DEBUG",
)

# Scan with automatic metrics logging
results = scan_and_process(
    directory=config.search_dir,
    extension=".mttl",
    recursive=True,
    config=config,  # Pass config for automatic metrics
)
```

---

## 📈 Metrics Output

When enabled, ProFiles appends `duration_ms` and `rate` to the `SCAN_COMPLETE` event logged after each scan operation:

```
2026-08-29 13:01:15 - INFO - MACBOOKFA.LOCAL: SCAN_COMPLETE dir=/path/to/scan filter="" ext=.mttl depth=10 files=150 duration_ms=245.600 rate=610.75 errors=0
```

### Metric Fields

| Field | Type | Description |
|-------|------|-------------|
| `dir` | string | Scanned directory path (or first root on multi-root scans, with `roots=N`) |
| `trigger` | string | Optional cause (`watch`, `barcode`, `auto`; omitted for explicit user scans) |
| `filter` | string | Active filter expression (`""` when empty) |
| `ext` | string | Extension filter (`*` for all) |
| `depth` | integer | Effective scan depth: 1 = selected directory only, N = N levels below it |
| `files` | integer | Number of files found matching criteria |
| `duration_ms` | float | Total scan duration in milliseconds (emitted when `scan_metrics: true`) |
| `rate` | float | Throughput in files processed per second (emitted when `scan_metrics: true`) |
| `errors` | integer | Number of errors encountered during scan |
| `skipped` | integer | Number of skipped entries (emitted only when `> 0`) |

---

## 🎯 Use Cases

### 1. **Performance Baseline**

Track scan performance over time to establish baselines:

```yaml
defaults:
  scan_metrics: true
```

**Example log output**:
```
2026-08-29 10:15:23 - INFO - HOST: SCAN_COMPLETE dir=/path/to/scan filter="" ext=.mttl depth=10 files=150 duration_ms=245.600 rate=610.75 errors=0
2026-08-29 10:20:45 - INFO - HOST: SCAN_COMPLETE dir=/path/to/scan filter="" ext=.mttl depth=10 files=152 duration_ms=251.300 rate=604.85 errors=0
2026-08-29 10:25:12 - INFO - HOST: SCAN_COMPLETE dir=/path/to/scan filter="" ext=.mttl depth=10 files=148 duration_ms=238.900 rate=619.51 errors=0
```

**Analysis**: Consistent performance around 600-620 files/second.

### 2. **Optimization Testing**

Test different exclusion patterns to improve scan speed:

```yaml
# Before optimization
defaults:
  search_exclude_dirs: [.git]
  scan_metrics: true

# After optimization - add more exclusions
defaults:
  search_exclude_dirs: [.git, __pycache__, bin, obj, tmp, Debug]
  scan_metrics: true
```

**Compare metrics**:
- **Before**: 1500 files, 2500ms, 600 files/sec
- **After**: 800 files, 900ms, 889 files/sec (+48% improvement)

### 3. **Recursive vs Non-Recursive**

Evaluate the performance impact of recursive scanning:

```yaml
# Shallow scan (Depth 1 — selected directory only)
defaults:
  max_search_depth: 1
  scan_metrics: true

# Recursive scan at the configured depth
defaults:
  max_search_depth: 10
  scan_metrics: true
```

### 4. **Large Directory Monitoring**

Monitor scans of very large directory trees (10,000+ files):

```
2026-08-29 13:05:00 - INFO - HOST: SCAN_COMPLETE dir=D:\Production\Tests filter="" ext=* depth=10 files=15420 duration_ms=3245.800 rate=4750.75 errors=0
```

**Insight**: ~4750 files/sec on large tree indicates healthy performance.

---

## 🔍 Troubleshooting

### Metrics Not Appearing

**Problem**: `scan_metrics: true` but no `duration_ms=`/`rate=` in logs.

**Solutions**:
1. Verify `verbose` is `INFO` (the default) or `DEBUG` — `WARNING` or higher suppresses `SCAN_COMPLETE`
2. Check log file path and permissions
3. Verify `scan_metrics: true` is in the active configuration

```yaml
defaults:
  verbose: INFO
  scan_metrics: true
```

### Slow Scan Performance

**Symptoms**: `rate` < 100 (or `SLOW_SCAN` WARNING entries for scans over 5 s)

**Possible causes**:
1. **Network drive** - Scanning over network is slower
2. **Antivirus** - Real-time scanning adds overhead
3. **Too many files** - Consider exclusions
4. **Deep recursive scan** - A shallow scan (Depth 1) is faster

**Recommendations**:
```yaml
defaults:
  # Add aggressive exclusions
  search_exclude_dirs: [.git, __pycache__, bin, obj, tmp, Debug, Release, .vs]
  search_exclude_files: ["*backup*", "*.tmp", "~$*", "*.log"]

  # Limit the scan depth if possible (1 = selected directory only)
  max_search_depth: 1

  # Enable metrics to verify improvement
  scan_metrics: true
```

### High Error Count

**Problem**: `errors` > 0 (or `skipped` > 0) in `SCAN_COMPLETE`

**Possible causes**:
1. Permission denied on some directories
2. File system errors
3. Locked files

**Action**: Check `SCAN_SKIPPED` / `PROCESSING_FAILED` entries in `profiles.log` for specific paths and adjust permissions or exclusions.

---

## 📊 Performance Benchmarks

### Typical Performance Ranges

| Scenario | Files/Second | Notes |
|----------|--------------|-------|
| **Local SSD, small tree (<1000 files)** | 2000-5000 | Excellent performance |
| **Local SSD, medium tree (1000-10000 files)** | 1000-3000 | Good performance |
| **Local HDD, large tree (10000+ files)** | 500-1500 | Acceptable |
| **Network drive (LAN)** | 200-800 | Expected slowdown |
| **Network drive (WAN)** | 50-200 | Significant latency |

### Optimization Tips

1. **Use exclusions** - Skip unnecessary directories
2. **Non-recursive scans** - When subdirectories aren't needed
3. **Local storage** - Avoid network drives for frequent scans
4. **SSD over HDD** - Significant performance difference
5. **Close file explorers** - Prevents file locking issues

---

## 🛠️ Advanced Usage

### Programmatic Metrics Access

For custom applications, access metrics directly:

```python
from profiles.core.telemetry.metrics import ScanTimer
import logging

logger = logging.getLogger(__name__)

timer = ScanTimer("/path/to/scan", depth=10)
timer.__enter__()

# Perform scan
results = perform_scan()

timer.record_files(len(results))
timer.__exit__(None, None, None)

# Access metrics programmatically
metrics = timer.get_metrics()
if metrics:
    logger.info(f"Scan completed: {metrics.file_count} files in {metrics.duration_ms:.2f}ms")
    logger.info(f"Throughput: {metrics.files_per_second:.2f} files/sec")
```

### Custom Logging Format

Configure custom log format to include metrics:

```python
import logging

logging.basicConfig(
    level=logging.DEBUG,
    format="%(asctime)s %(levelname)s [%(source)s] %(message)s",
    handlers=[logging.FileHandler("profiles.log"), logging.StreamHandler()],
)
```

---

## 🧪 Benchmark Script

The repo-root dev tool `benchmark.py` formalizes the manual A/B procedure
used for #227's performance gate (PR #235). It measures
`scan_and_process_dynamic` throughput (files/second) on a fixed tree across
three scenarios:

| Scenario    | Filter       | Columns           | Code path exercised |
|-------------|--------------|-------------------|---------------------|
| `plain`     | *(none)*     | none              | Zero-cost invariant — **the ±10% regression gate applies to this scenario** |
| `operators` | `size:>10mb` | none              | Collection-loop stat path |
| `columns`   | *(none)*     | template defaults | Worker-pool stat path |

Rate semantics: the `operators` scenario's rate is **matched** files per
scan-second — the numerator is the number of files passing the `size:>10mb`
filter (e.g. 4 on the current repo tree), not the whole tree — so use its
`duration_ms` for throughput comparisons. The ±10% regression gate applies
to the `plain` scenario only.

### Usage

```bash
uv run python benchmark.py                    # run all scenarios + print the report
uv run python benchmark.py --runs 5           # more measured runs (default 3, min 1)
uv run python benchmark.py --save             # also write benchmark-baseline.json
uv run python benchmark.py --compare          # also compare vs the baseline (exit 1 on regression)
uv run python benchmark.py --directory /path  # measure a different tree
```

- `--save` writes a machine-local baseline (path printed); `--compare`
  loads it, prints a verdict table and exits **1** if any scenario is a
  REGRESSION (baseline missing → exit 2).
- Verdicts: `PASS` (within ±10% of the baseline median rate; improvements
  pass), `REGRESSION` (slower by more than 10%), `STALE-TREE` (file count
  drifted >1% — warning only, delta still shown), `NEW` (scenario absent
  from the baseline).
- Baselines are machine-local: `benchmark-baseline.json` is **git-ignored**
  — only compare numbers recorded on the same machine, Python version and
  tree.
- PR #235's gate numbers (attribute columns at zero cost for `plain`) are
  reproducible with this script: save a baseline before a change, check out
  the change, re-run with `--compare`, and require `plain` to stay `PASS`.

---

## 📚 Related Documentation

- **[Configuration Reference](./configuration-profile.en.md)** - Full `.profiles` configuration guide
- **[Advanced Guide](./advanced/advanced-guide.en.md)** - CLI automation and programmatic API
- **[AGENTS.md](../AGENTS.md)** - Architecture and performance best practices

---

## 🔄 Version History

- **v2026.7.0** - Initial performance metrics implementation
- **v2026.8.0** - Added `scan_metrics` config option, integrated with GUI

---

*Last updated: 2026-08-03*
