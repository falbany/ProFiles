"""Telemetry subsystem — logging and diagnostic operations.

- :func:`configure_logger` — configure the global ``profiles`` logger
- :func:`get_logger` — get or create the default logger
- :class:`LoggerFactory` — factory for rotating-file loggers
- :class:`SourceFilter` — filter that injects a ``source`` field on records
- :mod:`events` — structured event helpers
- :mod:`log_viewer` — parse ``profiles.log`` into structured entries
"""

from __future__ import annotations

from profiles.core.telemetry.diagnostics import (
    LOG_FORMAT,
    LoggerFactory,
    SourceFilter,
    TelemetryRotatingFileHandler,
    configure_logger,
    get_logger,
    install_crash_hook,
)
from profiles.core.telemetry.events import (
    app_closed,
    app_started,
    command_exit,
    command_failed,
    command_timeout,
    config_create_failed,
    config_created,
    config_invalid,
    config_loaded,
    config_reload_failed,
    config_reloaded,
    external_opened,
    file_delete_failed,
    file_deleted,
    file_launch_failed,
    file_launched,
    file_not_a_file,
    file_not_found,
    file_open_config,
    file_open_log,
    file_revealed,
    hash_computed,
    processing_failed,
    scan_complete,
    scan_failed,
    scan_root_skipped,
    uncaught_exception,
    watch_disabled,
    watch_enabled,
    watch_error,
    web_client,
    workflow_aborted,
    workflow_step,
    workflow_step_failed,
)
from profiles.core.telemetry.log_viewer import (
    LOG_LEVELS,
    LogEntry,
    parse_log_line,
    read_log_entries,
)
from profiles.core.telemetry.metrics import ScanMetrics, ScanTimer

__all__ = [
    "LOG_FORMAT",
    "LOG_LEVELS",
    "LogEntry",
    "LoggerFactory",
    "SourceFilter",
    "TelemetryRotatingFileHandler",
    "configure_logger",
    "get_logger",
    "install_crash_hook",
    "parse_log_line",
    "read_log_entries",
    "ScanMetrics",
    "ScanTimer",
    "app_closed",
    "app_started",
    "command_exit",
    "command_failed",
    "command_timeout",
    "config_create_failed",
    "config_created",
    "config_invalid",
    "config_loaded",
    "config_reload_failed",
    "config_reloaded",
    "external_opened",
    "file_delete_failed",
    "file_deleted",
    "file_launch_failed",
    "file_launched",
    "file_not_a_file",
    "file_not_found",
    "file_open_config",
    "file_open_log",
    "file_revealed",
    "hash_computed",
    "processing_failed",
    "scan_complete",
    "scan_failed",
    "scan_root_skipped",
    "uncaught_exception",
    "watch_disabled",
    "watch_enabled",
    "watch_error",
    "web_client",
    "workflow_aborted",
    "workflow_step",
    "workflow_step_failed",
]
