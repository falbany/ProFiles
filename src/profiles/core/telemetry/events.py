"""Structured telemetry events for profiles.log.

Each helper emits one event line in the grammar::

    HOSTNAME: EVENT_NAME key="value" key=value ...

Reference: docs/superpowers/specs/2026-08-29-log-format-and-telemetry-design.md
"""

from __future__ import annotations

import logging
from typing import Final

# A scan slower than this (ms) also emits SLOW_SCAN as a WARNING.
SLOW_SCAN_THRESHOLD_MS = 5000.0

# Canonical format string for LOG_ROTATED; also used by the rotating
# handler's direct-dispatch emitter (see core.telemetry.diagnostics).
LOG_ROTATED_MSG = "LOG_ROTATED old_size_bytes=%d"

# COMMAND_OUTPUT's output= field is capped at this many characters of the
# ESCAPED text (issue #268 §6): longer values keep their first 2000 chars
# and the event gains truncated=true. Exactly 2000 chars is not truncation.
COMMAND_OUTPUT_MAX_CHARS: Final[int] = 2000

# ---------------------------------------------------------------------------
# Internal utilities
# ---------------------------------------------------------------------------


def _bool(b: bool) -> str:
    """Return lowercase boolean literal."""
    return "true" if b else "false"


def _quote(s: str) -> str:
    """Return s quoted if it contains spaces or =, else bare."""
    if not s:
        return '""'
    if any(c in s for c in ' "='):
        return f'"{s}"'
    return s


# ---------------------------------------------------------------------------
# Application lifecycle
# ---------------------------------------------------------------------------


def app_started(
    logger: logging.Logger,
    *,
    pid: int,
    version: str,
    headless: bool,
    python_version: str = "",
    os_name: str = "",
) -> None:
    """Emit APP_STARTED — the per-process instance marker and uptime anchor.

    ``pid`` is the first field, always present (issue #268 §5): it
    disambiguates interleaved instances after a desktop handoff. The
    emission itself lives on the common ``run()`` path in
    ``profiles.app`` so every mode (GUI, server-only, headless) gets it
    exactly once per process. ``python``/``os`` are the optional
    environment snapshot, appended when provided.
    """
    parts = [f"pid={pid}", f'version="{version}"', f"headless={_bool(headless)}"]
    if python_version:
        parts.append(f'python="{python_version}"')
    if os_name:
        parts.append(f'os="{os_name}"')
    logger.info("APP_STARTED %s", " ".join(parts))


def app_closed(logger: logging.Logger, *, uptime_s: float) -> None:
    """Emit APP_CLOSED — the process is shutting down (issue #268 §7).

    Emitted exactly once per process, on every mode's exit path, with
    the uptime measured from the APP_STARTED anchor. Callers stay
    silent when APP_STARTED never fired (e.g. a configuration failure
    exited first) — an uptime without a start event is meaningless.
    """
    logger.info("APP_CLOSED uptime_s=%.0f", uptime_s)


def log_rotated(logger: logging.Logger, *, old_size_bytes: int) -> None:
    """Emit LOG_ROTATED — the rotating file handler rolled the log over.

    Do not call this from inside a handler callback: Python 3.13's
    logger reentrancy guard drops records logged through
    ``Logger.handle`` while that thread is already handling one.  Use
    :func:`profiles.core.telemetry.diagnostics.emit_event_through_handlers`.
    """
    logger.info(LOG_ROTATED_MSG, old_size_bytes)


def uncaught_exception(logger: logging.Logger, *, type_name: str, error: str) -> None:
    """Emit UNCAUGHT_EXCEPTION — an exception escaped the excepthook."""
    logger.critical('UNCAUGHT_EXCEPTION type="%s" error="%s"', type_name, error)


def web_client(logger: logging.Logger, *, ip: str, path: str, user_agent: str = "") -> None:
    """Emit WEB_CLIENT — a web UI client connected for the first time."""
    parts = ['event="connected"', f'ip="{ip}"', f"path={_quote(path)}"]
    if user_agent:
        parts.append(f'ua="{user_agent}"')
    logger.info("WEB_CLIENT %s", " ".join(parts))


def web_client_reconnected(logger: logging.Logger, *, ip: str, path: str) -> None:
    """Emit WEB_CLIENT — a known client came back after the idle-disconnect window."""
    logger.info('WEB_CLIENT event="reconnected" ip="%s" path=%s', ip, _quote(path))


def web_client_left(logger: logging.Logger, *, ip: str, idle_s: int) -> None:
    """Emit WEB_CLIENT — a client stopped polling and is considered gone."""
    logger.info('WEB_CLIENT event="disconnected" ip="%s" idle_s=%d', ip, idle_s)


def toast(
    logger: logging.Logger,
    *,
    source: str,
    kind: str,
    message: str,
    applied: bool | None = None,
) -> None:
    """Emit TOAST — a UI toast notification mirrored into the log (issue #194).

    DEBUG by design ("nice to have, zero noise"): the record reaches
    ``profiles.log`` only when the config's ``verbose`` is ``DEBUG``.
    ``source`` distinguishes server-buffered events (``server``, logged at
    the :meth:`ServerState.record_external_event` choke point) from
    frontend toasts relayed by ``POST /api/logs/client`` (``web``).
    ``applied`` is only emitted when known — server handoff events carry
    it, frontend toasts do not.
    """
    parts = [f"source={_quote(source)}", f"kind={_quote(kind)}"]
    if applied is not None:
        parts.append(f"applied={_bool(applied)}")
    parts.append(f"msg={_quote(message)}")
    logger.debug("TOAST %s", " ".join(parts))


def server_started(logger: logging.Logger, *, host: str, port: int) -> None:
    """Emit SERVER_STARTED — the server first reached the serving state (§9).

    Logged once, on the FIRST successful bind of the process; rebinds
    (``stop()`` + ``start()`` through :meth:`BackgroundServer.rebind`)
    stay silent — host switches carry their own ``BIND_CHANGED`` event.
    Complements ``BIND_CHANGED``, which only fires on rebinds.
    """
    logger.info('SERVER_STARTED host="%s" port=%d', host, port)


def bind_changed(logger: logging.Logger, *, host: str, lan: bool) -> None:
    """Emit BIND_CHANGED — the server rebound between LAN exposure and loopback."""
    logger.info('BIND_CHANGED host="%s" lan=%s', host, "true" if lan else "false")


def bind_change_failed(logger: logging.Logger, *, host: str, error: str) -> None:
    """Emit BIND_CHANGE_FAILED — a rebind failed and the server reverted."""
    logger.warning('BIND_CHANGE_FAILED host="%s" error="%s"', host, error)


def app_restarting(logger: logging.Logger) -> None:
    """Emit APP_RESTARTING."""
    logger.info("APP_RESTARTING")


def app_launched(logger: logging.Logger, *, command: str) -> None:
    """Emit APP_LAUNCHED."""
    logger.info('APP_LAUNCHED command="%s"', command)


def app_gui_failed(logger: logging.Logger, *, error: str) -> None:
    """Emit APP_GUI_FAILED."""
    logger.error('APP_GUI_FAILED error="%s"', error)


# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------


def config_loaded(logger: logging.Logger, *, path: str, mode: str, release: str) -> None:
    """Emit CONFIG_LOADED."""
    logger.info('CONFIG_LOADED path=%s mode="%s" release="%s"', _quote(path), mode, release)


def config_reloaded(logger: logging.Logger, *, path: str) -> None:
    """Emit CONFIG_RELOADED."""
    logger.info("CONFIG_RELOADED path=%s", _quote(path))


def config_created(logger: logging.Logger, *, path: str) -> None:
    """Emit CONFIG_CREATED."""
    logger.info("CONFIG_CREATED path=%s", _quote(path))


def config_reload_failed(logger: logging.Logger, *, path: str, error: str) -> None:
    """Emit CONFIG_RELOAD_FAILED."""
    logger.error('CONFIG_RELOAD_FAILED path=%s error="%s"', _quote(path), error)


def config_invalid(
    logger: logging.Logger,
    *,
    path: str,
    error: str,
    line: int | None = None,
    col: int | None = None,
    field: str | None = None,
) -> None:
    """Emit CONFIG_INVALID — the active configuration file is unusable.

    *path* is required and comes first (issue #268 §3). ``line``/``col``
    (1-based) are emitted when the YAML syntax error carries a ruamel
    ``problem_mark``; ``field`` carries the dotted pydantic ``loc`` of a
    schema error. Each optional key is omitted when unknown. ``error`` is
    always the last key, and line breaks inside it are escaped so the
    record stays a single grammar-valid line (same rule as
    :func:`command_output`).
    """
    parts = [f"path={_quote(path)}"]
    if line is not None:
        parts.append(f"line={line:d}")
    if col is not None:
        parts.append(f"col={col:d}")
    if field:
        parts.append(f"field={_quote(field)}")
    escaped = error.replace("\r\n", "\n").replace("\r", "\n").replace("\n", "\\n")
    parts.append(f'error="{escaped}"')
    logger.error("CONFIG_INVALID %s", " ".join(parts))


def config_create_failed(logger: logging.Logger, *, path: str, error: str) -> None:
    """Emit CONFIG_CREATE_FAILED."""
    logger.error('CONFIG_CREATE_FAILED path=%s error="%s"', _quote(path), error)


# ---------------------------------------------------------------------------
# Scanning
# ---------------------------------------------------------------------------


def scan_complete(
    logger: logging.Logger,
    *,
    directory: str,
    extension: str,
    filter_text: str,
    files: int,
    depth: int,
    duration_ms: float | None,
    errors: int = 0,
    skipped: int = 0,
    roots: int = 1,
    trigger: str = "user",
) -> None:
    """Emit SCAN_COMPLETE at INFO; SLOW_SCAN at WARNING when slow.

    One unconditional line per scan (issue #268 §1, merging the old
    SCAN_METRICS DEBUG line): ``duration_ms`` and ``rate`` are appended
    only when timing actually ran — i.e. when *duration_ms* is not
    ``None`` (the ``scan_metrics``-gated fields). ``errors`` is always
    emitted, even ``errors=0``.

    ``depth`` is the effective scan depth (issue #253): 1 = selected
    directory only, N = N levels below it.

    ``roots`` is the number of filesystem roots the scan merged (#255).
    Single-root scans (the default) keep the exact single-root shape; a
    multi-root scan gains a ``roots=N`` attribution field right after
    ``dir=`` so a merged pass is distinguishable from a scan of its
    first folder (issue #257).

    ``trigger`` is WHY the scan ran (issue #268 §2): ``user`` (the
    default — explicit commands) keeps the field off the line; a
    machine-issued rescan renders ``trigger=<v>`` right after the
    ``dir=``/``roots=`` attribution block, before ``filter=``.

    ``skipped`` is the number of per-entry ``SCAN_SKIPPED`` emissions
    during the walk (issue #268 §4). It renders `` skipped=<n>`` at the
    very end of the line — after ``errors=`` — ONLY when ``> 0``, so
    healthy lines stay byte-stable.

    A scan slower than ``SLOW_SCAN_THRESHOLD_MS`` (only possible when
    timed) also emits ``SLOW_SCAN`` at WARNING with its tail ordered
    ``files= duration_ms= errors=``.
    """
    parts = [f"dir={_quote(directory)}"]
    if roots > 1:
        parts.append(f"roots={roots}")
    if trigger != "user":
        parts.append(f"trigger={trigger}")
    parts.append(f"filter={_quote(filter_text)}")
    parts.append(f"ext={_quote(extension)}")
    parts.append(f"depth={depth}")
    parts.append(f"files={files}")
    if duration_ms is not None:
        rate = files / (duration_ms / 1000) if duration_ms > 0 else 0.0
        parts.append(f"duration_ms={duration_ms:.3f}")
        parts.append(f"rate={rate:.2f}")
    parts.append(f"errors={errors}")
    if skipped > 0:
        parts.append(f"skipped={skipped}")
    logger.info("SCAN_COMPLETE %s", " ".join(parts))
    if duration_ms is not None and duration_ms > SLOW_SCAN_THRESHOLD_MS:
        attribution = f" roots={roots}" if roots > 1 else ""
        logger.warning(
            "SLOW_SCAN dir=%s%s files=%d duration_ms=%.3f errors=%d",
            _quote(directory),
            attribution,
            files,
            duration_ms,
            errors,
        )


def scan_failed(logger: logging.Logger, *, directory: str, error: str) -> None:
    """Emit SCAN_FAILED."""
    logger.warning('SCAN_FAILED dir=%s error="%s"', _quote(directory), error)


def scan_skipped(logger: logging.Logger, *, path: str, error: str) -> None:
    """Emit SCAN_SKIPPED at WARNING (per-entry / per-directory scan skip).

    WARNING since #268 §4 — a skipped file is data loss, visible at
    default verbosity. Deliberately unthrottled (user-ruled): a flood
    of these lines IS the signal; the per-scan total rides on the
    ``skipped=`` field of :func:`scan_complete`.
    """
    logger.warning('SCAN_SKIPPED path=%s error="%s"', _quote(path), error)


def scan_root_skipped(logger: logging.Logger, *, root: str, reason: str) -> None:
    """Emit SCAN_ROOT_SKIPPED at DEBUG — a configured root excluded from the scan.

    A multi-root selection's missing folders are filtered before the
    pipeline walks anything (#255); this line names each skipped root so
    the log records what was NOT scanned and the response warning and
    ``profiles.log`` agree (issue #257).
    """
    logger.debug('SCAN_ROOT_SKIPPED root=%s reason="%s"', _quote(root), reason)


# ---------------------------------------------------------------------------
# Watch mode
# ---------------------------------------------------------------------------


def watch_enabled(logger: logging.Logger, *, roots: int) -> None:
    """Emit WATCH_ENABLED — the watcher set was (re)built onto *roots* folders.

    INFO like the other state transitions. Covers both a user enable and a
    scan's re-target onto changed roots/intent (the same
    ``_start_watchers`` path), so which roots were watched stays
    reconstructible from the log (issue #257).
    """
    logger.info("WATCH_ENABLED roots=%d", roots)


def watch_disabled(logger: logging.Logger, *, roots: int, reason: str = "") -> None:
    """Emit WATCH_DISABLED — the active watcher set was stopped.

    INFO for a plain user disable; WARNING when *reason* names a
    degradation (e.g. the scanned directory vanished). *roots* is the
    number of pollers that were running. Nothing is logged when no
    watcher was active — a no-op disable is not a state change.
    """
    if reason:
        logger.warning('WATCH_DISABLED roots=%d reason="%s"', roots, reason)
    else:
        logger.info("WATCH_DISABLED roots=%d", roots)


def watch_error(logger: logging.Logger, *, root: str, error: str, remaining: int) -> None:
    """Emit WATCH_ERROR — one root's watcher died and left the set.

    WARNING: *root* is the dead root, *remaining* the watcher count after
    its removal (0 = the watch degraded fully off; the other roots of a
    group keep watching — graceful degradation, #255). Makes post-mortems
    like "which root dropped, when, did the rest survive?" reconstructible
    from the log alone (issue #257).
    """
    logger.warning('WATCH_ERROR root=%s error="%s" remaining=%d', _quote(root), error, remaining)


# ---------------------------------------------------------------------------
# UI / Theme / Language
# ---------------------------------------------------------------------------


def theme_switched(logger: logging.Logger, *, value: str, warnings: int = 0) -> None:
    """Emit THEME_SWITCHED."""
    logger.info('THEME_SWITCHED value="%s" warnings=%d', value, warnings)


def lang_switched(logger: logging.Logger, *, value: str) -> None:
    """Emit LANG_SWITCHED."""
    logger.info('LANG_SWITCHED value="%s"', value)


def wcag_contrast_faint(logger: logging.Logger, *, pair: str, ratio: str, fg: str, bg: str) -> None:
    """Emit WCAG_CONTRAST_FAINT."""
    logger.warning('WCAG_CONTRAST_FAINT pair="%s" ratio=%s fg=%s bg=%s', pair, ratio, fg, bg)


# ---------------------------------------------------------------------------
# File operations
# ---------------------------------------------------------------------------


def file_open_config(logger: logging.Logger, *, path: str) -> None:
    """Emit FILE_OPEN_CONFIG."""
    logger.info("FILE_OPEN_CONFIG path=%s", _quote(path))


def file_open_log(logger: logging.Logger, *, path: str) -> None:
    """Emit FILE_OPEN_LOG."""
    logger.info("FILE_OPEN_LOG path=%s", _quote(path))


def file_not_found(logger: logging.Logger, *, path: str) -> None:
    """Emit FILE_NOT_FOUND."""
    logger.warning("FILE_NOT_FOUND path=%s", _quote(path))


def file_not_a_file(logger: logging.Logger, *, path: str) -> None:
    """Emit FILE_NOT_A_FILE."""
    logger.warning("FILE_NOT_A_FILE path=%s", _quote(path))


def file_launch_failed(logger: logging.Logger, *, path: str, error: str) -> None:
    """Emit FILE_LAUNCH_FAILED."""
    logger.error('FILE_LAUNCH_FAILED path=%s error="%s"', _quote(path), error)


def file_deleted(logger: logging.Logger, *, path: str) -> None:
    """Emit FILE_DELETED."""
    logger.info("FILE_DELETED path=%s", _quote(path))


def file_delete_failed(logger: logging.Logger, *, path: str, error: str) -> None:
    """Emit FILE_DELETE_FAILED."""
    logger.error('FILE_DELETE_FAILED path=%s error="%s"', _quote(path), error)


def file_launched(
    logger: logging.Logger,
    *,
    path: str,
    version: str = "",
    user: str = "",
    args: str = "",
) -> None:
    """Emit FILE_LAUNCHED (merges the old USER=… audit line)."""
    parts = [f"path={_quote(path)}"]
    if version:
        parts.append(f'version="{version}"')
    if user:
        parts.append(f'user="{user}"')
    if args:
        parts.append(f'args="{args}"')
    logger.info("FILE_LAUNCHED %s", " ".join(parts))


# ---------------------------------------------------------------------------
# Workflow
# ---------------------------------------------------------------------------


def workflow_step(
    logger: logging.Logger,
    *,
    index: int,
    total: int,
    action: str,
    result: str,
    phase: str = "pre",
) -> None:
    """Emit WORKFLOW_STEP."""
    logger.info(
        'WORKFLOW_STEP index=%d total=%d action="%s" result="%s" phase="%s"',
        index,
        total,
        action,
        result,
        phase,
    )


def workflow_step_failed(logger: logging.Logger, *, failmode: str, action: str) -> None:
    """Emit WORKFLOW_STEP_FAILED."""
    logger.warning('WORKFLOW_STEP_FAILED failmode="%s" action="%s"', failmode, action)


def workflow_aborted(logger: logging.Logger, *, reason: str) -> None:
    """Emit WORKFLOW_ABORTED."""
    logger.error('WORKFLOW_ABORTED reason="%s"', reason)


def processing_failed(logger: logging.Logger, *, path: str, error: str) -> None:
    """Emit PROCESSING_FAILED."""
    logger.error('PROCESSING_FAILED path=%s error="%s"', _quote(path), error)


# ---------------------------------------------------------------------------
# Commands
# ---------------------------------------------------------------------------


def command_timeout(logger: logging.Logger, *, timeout_s: int, command: str) -> None:
    """Emit COMMAND_TIMEOUT."""
    logger.warning('COMMAND_TIMEOUT timeout_s=%d command="%s"', timeout_s, command)


def command_exit(logger: logging.Logger, *, code: int, command: str) -> None:
    """Emit COMMAND_EXIT."""
    logger.debug('COMMAND_EXIT code=%d command="%s"', code, command)


def command_failed(logger: logging.Logger, *, error: str, command: str) -> None:
    """Emit COMMAND_FAILED."""
    logger.error('COMMAND_FAILED error="%s" command="%s"', error, command)


def command_output(logger: logging.Logger, *, code: int, command: str, output: str) -> None:
    """Emit COMMAND_OUTPUT — captured stdout+stderr of a blocking command.

    Line breaks are escaped so the event stays a single, grammar-valid
    log line that the web log viewer renders as one entry per command.
    The escaped text is then capped at ``COMMAND_OUTPUT_MAX_CHARS``
    characters: longer values keep their first 2000 chars and the event
    gains ``truncated=true`` after ``output=``. Logged at INFO when the
    command succeeded, WARNING otherwise.
    """
    escaped = output.replace("\r\n", "\n").replace("\r", "\n").replace("\n", "\\n")
    level = logging.INFO if code == 0 else logging.WARNING
    if len(escaped) > COMMAND_OUTPUT_MAX_CHARS:
        logger.log(
            level,
            'COMMAND_OUTPUT code=%d command="%s" output="%s" truncated=true',
            code,
            command,
            escaped[:COMMAND_OUTPUT_MAX_CHARS],
        )
    else:
        logger.log(level, 'COMMAND_OUTPUT code=%d command="%s" output="%s"', code, command, escaped)


# ---------------------------------------------------------------------------
# Context menu — right-click actions
# ---------------------------------------------------------------------------


def file_revealed(logger: logging.Logger, *, path: str, status: str, error: str = "") -> None:
    """Emit FILE_REVEALED. status is "ok" or "failed"."""
    if error:
        logger.debug(
            'FILE_REVEALED path=%s status="%s" error="%s"',
            _quote(path),
            status,
            error,
        )
    else:
        logger.debug('FILE_REVEALED path=%s status="%s"', _quote(path), status)


def external_opened(
    logger: logging.Logger, *, kind: str, path: str, status: str, reason: str = "", error: str = ""
) -> None:
    """Emit EXTERNAL_OPENED. kind is "folder" or "terminal"."""
    parts = [f'kind="{kind}"', f"path={_quote(path)}", f'status="{status}"']
    if reason:
        parts.append(f'reason="{reason}"')
    if error:
        parts.append(f'error="{error}"')
    logger.debug("EXTERNAL_OPENED %s", " ".join(parts))


def filter_changed(logger: logging.Logger, *, kind: str, value: str) -> None:
    """Emit FILTER_CHANGED. kind is "folder" or "extension"."""
    logger.info('FILTER_CHANGED kind="%s" value=%s', kind, _quote(value))


def filter_rejected(logger: logging.Logger, *, kind: str, reason: str, value: str) -> None:
    """Emit FILTER_REJECTED. reason describes why the filter was not applied."""
    logger.debug(
        'FILTER_REJECTED kind="%s" reason="%s" value=%s',
        kind,
        reason,
        _quote(value),
    )


def hash_computed(
    logger: logging.Logger,
    *,
    algorithm: str,
    path: str,
    status: str,
    duration_ms: float = 0.0,
    reason: str = "",
    error: str = "",
) -> None:
    """Emit HASH_COMPUTED. status is "ok", "failed", or "rejected"."""
    if status == "ok":
        logger.info(
            'HASH_COMPUTED algorithm="%s" path=%s status="ok" duration_ms=%.3f',
            algorithm,
            _quote(path),
            duration_ms,
        )
    elif status == "failed":
        logger.debug(
            'HASH_COMPUTED algorithm="%s" path=%s status="failed" error="%s"',
            algorithm,
            _quote(path),
            error,
        )
    else:  # rejected
        logger.debug(
            'HASH_COMPUTED algorithm="%s" path=%s status="rejected" reason="%s"',
            algorithm,
            _quote(path),
            reason,
        )


def hash_verified(
    logger: logging.Logger,
    *,
    algorithm: str,
    path: str,
    match: bool | None = None,
    status: str = "",
    reason: str = "",
    error: str = "",
) -> None:
    """Emit HASH_VERIFIED. match is True/False for verification outcomes;
    pass status="rejected" or status="failed" with reason/error for pre-checks."""
    if match is True:
        logger.info(
            'HASH_VERIFIED algorithm="%s" path=%s match=true',
            algorithm,
            _quote(path),
        )
    elif match is False:
        logger.warning(
            'HASH_VERIFIED algorithm="%s" path=%s match=false',
            algorithm,
            _quote(path),
        )
    elif status == "failed":
        logger.debug(
            'HASH_VERIFIED algorithm="%s" path=%s status="failed" error="%s"',
            algorithm,
            _quote(path),
            error,
        )
    else:  # rejected
        logger.debug(
            'HASH_VERIFIED algorithm="%s" path=%s status="rejected" reason="%s"',
            algorithm,
            _quote(path),
            reason,
        )
