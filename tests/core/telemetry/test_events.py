"""Tests for events.py structured telemetry helpers."""

import logging
import re

import pytest

from profiles.core.telemetry.events import (
    COMMAND_OUTPUT_MAX_CHARS,
    _bool,
    _escape_newlines,
    _quote,
    app_closed,
    app_started,
    bind_changed,
    command_exit,
    command_failed,
    command_output,
    command_timeout,
    config_create_failed,
    config_created,
    config_invalid,
    config_loaded,
    config_reload_failed,
    config_reloaded,
    degraded,
    external_opened,
    file_delete_failed,
    file_deleted,
    file_exported,
    file_launch_failed,
    file_launched,
    file_not_a_file,
    file_not_found,
    file_open_config,
    file_open_log,
    file_revealed,
    hash_computed,
    odoc_capture,
    processing_failed,
    scan_complete,
    scan_failed,
    scan_root_skipped,
    scan_skipped,
    server_started,
    toast,
    trace,
    watch_disabled,
    watch_enabled,
    watch_error,
    web_client,
    web_client_left,
    web_client_reconnected,
    workflow_aborted,
    workflow_step,
    workflow_step_failed,
)

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


class TestBool:
    def test_true(self) -> None:
        assert _bool(True) == "true"

    def test_false(self) -> None:
        assert _bool(False) == "false"


class TestQuote:
    def test_bare_word(self) -> None:
        assert _quote("hello") == "hello"

    def test_quoted_spaces(self) -> None:
        assert _quote("hello world") == '"hello world"'

    def test_quoted_equals(self) -> None:
        assert _quote("a=b") == '"a=b"'

    def test_quoted_empty(self) -> None:
        assert _quote("") == '""'


class TestEscapeNewlines:
    def test_leaves_single_line_untouched(self) -> None:
        assert _escape_newlines("plain text") == "plain text"

    def test_normalizes_crlf_cr_and_lf(self) -> None:
        assert _escape_newlines("a\r\nb\rc\nd") == "a\\nb\\nc\\nd"


# ---------------------------------------------------------------------------
# Application lifecycle
# ---------------------------------------------------------------------------


class TestAppEvents:
    def test_started(self, caplog: pytest.LogCaptureFixture) -> None:
        """pid is the first field of APP_STARTED (issue #268 §5)."""
        logger = logging.getLogger("test_started")
        with caplog.at_level(logging.INFO, logger=logger.name):
            app_started(logger, pid=4242, version="1.0.0", headless=False)
        assert (
            caplog.records[0].getMessage() == 'APP_STARTED pid=4242 version="1.0.0" headless=false'
        )

    def test_started_with_environment(self, caplog: pytest.LogCaptureFixture) -> None:
        """APP_STARTED carries the Python version and OS when provided."""
        logger = logging.getLogger("test_started_env")
        with caplog.at_level(logging.INFO, logger=logger.name):
            app_started(
                logger,
                pid=7,
                version="2026.8.0",
                headless=False,
                python_version="3.11.4",
                os_name="Windows 11",
            )
        assert (
            caplog.records[0].getMessage() == 'APP_STARTED pid=7 version="2026.8.0" headless=false '
            'python="3.11.4" os="Windows 11"'
        )

    def test_started_headless(self, caplog: pytest.LogCaptureFixture) -> None:
        logger = logging.getLogger("test_started_headless")
        with caplog.at_level(logging.INFO, logger=logger.name):
            app_started(logger, pid=99, version="1.0.0", headless=True)
        assert caplog.records[0].getMessage() == 'APP_STARTED pid=99 version="1.0.0" headless=true'

    def test_closed(self, caplog: pytest.LogCaptureFixture) -> None:
        logger = logging.getLogger("test_closed")
        with caplog.at_level(logging.INFO, logger=logger.name):
            app_closed(logger, uptime_s=42.7)
        assert "APP_CLOSED uptime_s=43" in caplog.text


# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------


class TestConfigEvents:
    def test_loaded(self, caplog: pytest.LogCaptureFixture) -> None:
        logger = logging.getLogger("test_loaded")
        with caplog.at_level(logging.INFO, logger=logger.name):
            config_loaded(logger, path="/a/b/.profiles", mode="auto", release="2026.7.0")
        text = caplog.text
        assert "CONFIG_LOADED" in text
        assert "path=/a/b/.profiles" in text
        assert 'mode="auto"' in text
        assert 'release="2026.7.0"' in text

    def test_reloaded(self, caplog: pytest.LogCaptureFixture) -> None:
        logger = logging.getLogger("test_reloaded")
        with caplog.at_level(logging.INFO, logger=logger.name):
            config_reloaded(logger, path="/a/b/.profiles")
        assert "CONFIG_RELOADED path=/a/b/.profiles" in caplog.text

    def test_created(self, caplog: pytest.LogCaptureFixture) -> None:
        logger = logging.getLogger("test_created")
        with caplog.at_level(logging.INFO, logger=logger.name):
            config_created(logger, path="/a/b/.profiles")
        assert "CONFIG_CREATED path=/a/b/.profiles" in caplog.text

    def test_reload_failed(self, caplog: pytest.LogCaptureFixture) -> None:
        logger = logging.getLogger("test_reload_failed")
        with caplog.at_level(logging.ERROR, logger=logger.name):
            config_reload_failed(logger, path="/a/b/.profiles", error="parse error")
        assert 'CONFIG_RELOAD_FAILED path=/a/b/.profiles error="parse error"' in caplog.text

    def test_reload_failed_escapes_newlines_in_error(
        self, caplog: pytest.LogCaptureFixture
    ) -> None:
        """Multi-line error strings (e.g. ruamel/pydantic) stay on one log line."""
        logger = logging.getLogger("test_reload_failed_escapes")
        with caplog.at_level(logging.ERROR, logger=logger.name):
            config_reload_failed(
                logger,
                path="/a/b/.profiles",
                error="line 1\r\nline 2\nline 3\rline 4",
            )
        assert len(caplog.records) == 1
        message = caplog.records[0].getMessage()
        assert "\n" not in message
        assert "\r" not in message
        assert (
            message
            == 'CONFIG_RELOAD_FAILED path=/a/b/.profiles error="line 1\\nline 2\\nline 3\\nline 4"'
        )

    def test_invalid_minimal(self, caplog: pytest.LogCaptureFixture) -> None:
        """Without a ruamel mark or a pydantic loc only path= and error= appear."""
        logger = logging.getLogger("test_invalid_minimal")
        with caplog.at_level(logging.ERROR, logger=logger.name):
            config_invalid(logger, path="/a/.profiles", error="missing key")
        assert 'CONFIG_INVALID path=/a/.profiles error="missing key"' in caplog.text

    def test_invalid_full_shape(self, caplog: pytest.LogCaptureFixture) -> None:
        """Key order is path, line, col, field, then error last (design §3)."""
        logger = logging.getLogger("test_invalid_full_shape")
        with caplog.at_level(logging.ERROR, logger=logger.name):
            config_invalid(
                logger,
                path="/a b/base.profiles",
                error="ScannerError: mapping values are not allowed here",
                line=12,
                col=3,
                field="defaults theme",
            )
        record = next(r for r in caplog.records if "CONFIG_INVALID" in r.getMessage())
        assert (
            record.getMessage()
            == 'CONFIG_INVALID path="/a b/base.profiles" line=12 col=3 field="defaults theme" '
            'error="ScannerError: mapping values are not allowed here"'
        )

    def test_invalid_escapes_newlines_in_error(self, caplog: pytest.LogCaptureFixture) -> None:
        """Multi-line error strings are escaped so the record stays one line."""
        logger = logging.getLogger("test_invalid_escapes")
        with caplog.at_level(logging.ERROR, logger=logger.name):
            config_invalid(
                logger,
                path="/a/.profiles",
                error="ValidationError: 1 error\ndefaults.theme\n  bad value",
            )
        record = next(r for r in caplog.records if "CONFIG_INVALID" in r.getMessage())
        assert "\n" not in record.getMessage()
        assert 'error="ValidationError: 1 error\\ndefaults.theme\\n  bad value"' in (
            record.getMessage()
        )

    def test_create_failed(self, caplog: pytest.LogCaptureFixture) -> None:
        logger = logging.getLogger("test_create_failed")
        with caplog.at_level(logging.ERROR, logger=logger.name):
            config_create_failed(logger, path="/a/b/.profiles", error="disk full")
        assert 'CONFIG_CREATE_FAILED path=/a/b/.profiles error="disk full"' in caplog.text


# ---------------------------------------------------------------------------
# Scanning
# ---------------------------------------------------------------------------


class TestScanEvents:
    def test_complete_metrics_on_exact_shape(self, caplog: pytest.LogCaptureFixture) -> None:
        """scan_metrics ON: one INFO line, UI-coherent order, timing tail before errors."""
        logger = logging.getLogger("test_scan_complete")
        with caplog.at_level(logging.INFO, logger=logger.name):
            scan_complete(
                logger,
                directory="base",
                extension="*",
                filter_text="",
                files=284,
                depth=3,
                duration_ms=25.657,
                errors=0,
            )
        records = [r for r in caplog.records if r.message.startswith("SCAN_COMPLETE")]
        assert len(records) == 1
        assert records[0].levelno == logging.INFO
        assert (
            records[0].message == 'SCAN_COMPLETE dir=base filter="" ext=* depth=3 files=284 '
            "duration_ms=25.657 rate=11069.10 errors=0"
        )

    def test_complete_metrics_off_still_emitted(self, caplog: pytest.LogCaptureFixture) -> None:
        """scan_metrics OFF: the line is unconditional; the timing tail is omitted."""
        logger = logging.getLogger("test_scan_no_timing")
        with caplog.at_level(logging.INFO, logger=logger.name):
            scan_complete(
                logger,
                directory="base",
                extension="*",
                filter_text="",
                files=284,
                depth=3,
                duration_ms=None,
            )
        records = [r for r in caplog.records if r.message.startswith("SCAN_COMPLETE")]
        assert len(records) == 1
        assert records[0].levelno == logging.INFO
        assert (
            records[0].message
            == 'SCAN_COMPLETE dir=base filter="" ext=* depth=3 files=284 errors=0'
        )

    def test_no_scan_metrics_at_any_level(self, caplog: pytest.LogCaptureFixture) -> None:
        """SCAN_METRICS is gone (#268 §1): no DEBUG companion line, ever."""
        logger = logging.getLogger("test_scan_no_metrics")
        with caplog.at_level(logging.DEBUG, logger=logger.name):
            scan_complete(
                logger,
                directory="base",
                extension="*",
                filter_text="",
                files=100,
                depth=1,
                duration_ms=10.0,
                errors=1,
            )
        assert "SCAN_METRICS" not in caplog.text

    def test_failed(self, caplog: pytest.LogCaptureFixture) -> None:
        logger = logging.getLogger("test_scan_failed")
        with caplog.at_level(logging.WARNING, logger=logger.name):
            scan_failed(logger, directory="/bad", error="permission denied")
        assert "SCAN_FAILED" in caplog.text

    def test_slow_scan_tail_order(self, caplog: pytest.LogCaptureFixture) -> None:
        """SLOW_SCAN tail is re-ordered: dir= [roots=] files= duration_ms= errors=."""
        logger = logging.getLogger("test_slow_scan")
        with caplog.at_level(logging.WARNING, logger=logger.name):
            scan_complete(
                logger,
                directory="base",
                extension="*",
                filter_text="",
                files=750,
                depth=3,
                duration_ms=7500.0,
                errors=1,
            )
        assert (
            "SLOW_SCAN dir=base files=750 duration_ms=7500.000 rate=100.00 errors=1" in caplog.text
        )

    def test_no_slow_scan_when_untimed(self, caplog: pytest.LogCaptureFixture) -> None:
        """duration_ms=None (scan_metrics OFF) never emits SLOW_SCAN."""
        logger = logging.getLogger("test_slow_scan_untimed")
        with caplog.at_level(logging.WARNING, logger=logger.name):
            scan_complete(
                logger,
                directory="/remote",
                extension="*",
                filter_text="",
                files=10000,
                depth=10,
                duration_ms=None,
            )
        assert "SLOW_SCAN" not in caplog.text

    def test_fast_scan_emits_no_slow_scan(self, caplog: pytest.LogCaptureFixture) -> None:
        """A fast scan does not emit SLOW_SCAN."""
        logger = logging.getLogger("test_fast_scan")
        with caplog.at_level(logging.WARNING, logger=logger.name):
            scan_complete(
                logger,
                directory="/local",
                extension="*",
                filter_text="",
                files=1000,
                depth=1,
                duration_ms=25.0,
            )
        assert "SLOW_SCAN" not in caplog.text

    def test_multi_root_attribution(self, caplog: pytest.LogCaptureFixture) -> None:
        """roots=N lands right after dir= on SCAN_COMPLETE and SLOW_SCAN when > 1."""
        logger = logging.getLogger("test_scan_roots")
        with caplog.at_level(logging.DEBUG, logger=logger.name):
            scan_complete(
                logger,
                directory="base",
                extension="*",
                filter_text="",
                files=1612,
                depth=10,
                duration_ms=7500.0,
                errors=0,
                roots=2,
            )
        text = caplog.text
        assert "SCAN_COMPLETE dir=base roots=2 filter=" in text
        assert (
            "SLOW_SCAN dir=base roots=2 files=1612 duration_ms=7500.000 rate=214.93 errors=0"
            in text
        )
        assert "SCAN_METRICS" not in text

    def test_single_root_keeps_legacy_shape(self, caplog: pytest.LogCaptureFixture) -> None:
        """The default roots=1 emits no roots= field (log-parser back-compat)."""
        logger = logging.getLogger("test_scan_single_root")
        with caplog.at_level(logging.DEBUG, logger=logger.name):
            scan_complete(
                logger,
                directory="base",
                extension="*",
                filter_text="",
                files=10,
                depth=10,
                duration_ms=1.0,
            )
        assert "roots=" not in caplog.text

    def test_trigger_watch_renders_after_attribution_block(
        self, caplog: pytest.LogCaptureFixture
    ) -> None:
        """A non-user trigger renders right after the dir=/roots= block, before filter=."""
        logger = logging.getLogger("test_scan_trigger_watch")
        with caplog.at_level(logging.INFO, logger=logger.name):
            scan_complete(
                logger,
                directory="base",
                extension="*",
                filter_text="",
                files=284,
                depth=3,
                duration_ms=25.657,
                errors=0,
                trigger="watch",
            )
        records = [r for r in caplog.records if r.message.startswith("SCAN_COMPLETE")]
        assert len(records) == 1
        assert (
            records[0].message == 'SCAN_COMPLETE dir=base trigger=watch filter="" ext=* depth=3 '
            "files=284 duration_ms=25.657 rate=11069.10 errors=0"
        )

    def test_trigger_lands_between_roots_and_filter(self, caplog: pytest.LogCaptureFixture) -> None:
        """On a multi-root scan the trigger follows roots=N (attribution block order)."""
        logger = logging.getLogger("test_scan_trigger_roots")
        with caplog.at_level(logging.DEBUG, logger=logger.name):
            scan_complete(
                logger,
                directory="a",
                extension="*",
                filter_text="",
                files=1612,
                depth=10,
                duration_ms=25.657,
                errors=0,
                roots=2,
                trigger="watch",
            )
        text = caplog.text
        assert "SCAN_COMPLETE dir=a roots=2 trigger=watch filter=" in text

    def test_trigger_default_emits_no_field(self, caplog: pytest.LogCaptureFixture) -> None:
        """The default trigger=user emits no trigger= field (conditional-field precedent)."""
        logger = logging.getLogger("test_scan_trigger_default")
        with caplog.at_level(logging.DEBUG, logger=logger.name):
            scan_complete(
                logger,
                directory="base",
                extension="*",
                filter_text="",
                files=10,
                depth=3,
                duration_ms=1.0,
            )
        records = [r for r in caplog.records if r.message.startswith("SCAN_COMPLETE")]
        assert records and "trigger=" not in records[0].message

    def test_skipped_appends_after_errors_when_positive(
        self, caplog: pytest.LogCaptureFixture
    ) -> None:
        """skipped=N renders at the very end of the line, after errors= (#268 §4)."""
        logger = logging.getLogger("test_scan_skipped_field")
        with caplog.at_level(logging.INFO, logger=logger.name):
            scan_complete(
                logger,
                directory="base",
                extension="*",
                filter_text="",
                files=284,
                depth=3,
                duration_ms=25.657,
                errors=0,
                skipped=3,
            )
        records = [r for r in caplog.records if r.message.startswith("SCAN_COMPLETE")]
        assert len(records) == 1
        assert (
            records[0].message == 'SCAN_COMPLETE dir=base filter="" ext=* depth=3 files=284 '
            "duration_ms=25.657 rate=11069.10 errors=0 skipped=3"
        )

    def test_skipped_zero_omits_field(self, caplog: pytest.LogCaptureFixture) -> None:
        """Healthy lines stay byte-stable: no skipped= field when skipped == 0."""
        logger = logging.getLogger("test_scan_skipped_zero")
        with caplog.at_level(logging.INFO, logger=logger.name):
            scan_complete(
                logger,
                directory="base",
                extension="*",
                filter_text="",
                files=10,
                depth=3,
                duration_ms=None,
            )
        records = [r for r in caplog.records if r.message.startswith("SCAN_COMPLETE")]
        assert records and "skipped=" not in records[0].message

    def test_scan_skipped_is_warning(self, caplog: pytest.LogCaptureFixture) -> None:
        """Per-entry SCAN_SKIPPED is WARNING — data loss visible by default (#268 §4)."""
        logger = logging.getLogger("test_scan_skipped_level")
        with caplog.at_level(logging.WARNING, logger=logger.name):
            scan_skipped(logger, path="/a/bad.txt", error="permission denied")
        records = [r for r in caplog.records if r.message.startswith("SCAN_SKIPPED")]
        assert len(records) == 1
        assert records[0].levelno == logging.WARNING
        assert records[0].message == 'SCAN_SKIPPED path=/a/bad.txt error="permission denied"'

    def test_root_skipped_debug(self, caplog: pytest.LogCaptureFixture) -> None:
        """A skipped configured root is logged at DEBUG with its reason."""
        logger = logging.getLogger("test_scan_root_skipped")
        with caplog.at_level(logging.DEBUG, logger=logger.name):
            scan_root_skipped(logger, root="/gone", reason="folder does not exist")
        assert 'SCAN_ROOT_SKIPPED root=/gone reason="folder does not exist"' in caplog.text

    def test_root_skipped_quotes_paths_with_spaces(self, caplog: pytest.LogCaptureFixture) -> None:
        """Root paths containing spaces are emitted quoted (grammar-valid)."""
        logger = logging.getLogger("test_scan_root_skipped_quoted")
        with caplog.at_level(logging.DEBUG, logger=logger.name):
            scan_root_skipped(logger, root="/home/My Files", reason="folder does not exist")
        assert 'SCAN_ROOT_SKIPPED root="/home/My Files"' in caplog.text


# ---------------------------------------------------------------------------
# Watch mode
# ---------------------------------------------------------------------------


class TestWatchEvents:
    def test_watch_enabled(self, caplog: pytest.LogCaptureFixture) -> None:
        """WATCH_ENABLED carries the watched root count at INFO."""
        logger = logging.getLogger("test_watch_enabled")
        with caplog.at_level(logging.INFO, logger=logger.name):
            watch_enabled(logger, roots=2)
        assert "WATCH_ENABLED roots=2" in caplog.text

    def test_watch_disabled_plain_info(self, caplog: pytest.LogCaptureFixture) -> None:
        """A plain user disable logs WATCH_DISABLED at INFO with no reason."""
        logger = logging.getLogger("test_watch_disabled")
        with caplog.at_level(logging.INFO, logger=logger.name):
            watch_disabled(logger, roots=1)
        assert "WATCH_DISABLED roots=1" in caplog.text

    def test_watch_disabled_with_reason_is_warning(self, caplog: pytest.LogCaptureFixture) -> None:
        """A degradation stop (dead directory) logs WATCH_DISABLED at WARNING."""
        logger = logging.getLogger("test_watch_disabled_reason")
        with caplog.at_level(logging.WARNING, logger=logger.name):
            watch_disabled(logger, roots=2, reason="Watch stopped: directory does not exist")
        assert (
            'WATCH_DISABLED roots=2 reason="Watch stopped: directory does not exist"' in caplog.text
        )

    def test_watch_error(self, caplog: pytest.LogCaptureFixture) -> None:
        """WATCH_ERROR names the dead root, the message and the survivors."""
        logger = logging.getLogger("test_watch_error")
        with caplog.at_level(logging.WARNING, logger=logger.name):
            watch_error(logger, root="/dead root", error="cannot walk", remaining=1)
        assert 'WATCH_ERROR root="/dead root" error="cannot walk" remaining=1' in caplog.text


# ---------------------------------------------------------------------------
# File operations
# ---------------------------------------------------------------------------


class TestFileEvents:
    def test_open_config(self, caplog: pytest.LogCaptureFixture) -> None:
        logger = logging.getLogger("test_open_config")
        with caplog.at_level(logging.INFO, logger=logger.name):
            file_open_config(logger, path="/a/.profiles")
        assert "FILE_OPEN_CONFIG path=/a/.profiles" in caplog.text

    def test_open_log(self, caplog: pytest.LogCaptureFixture) -> None:
        logger = logging.getLogger("test_open_log")
        with caplog.at_level(logging.INFO, logger=logger.name):
            file_open_log(logger, path="/a/profiles.log")
        assert "FILE_OPEN_LOG path=/a/profiles.log" in caplog.text

    def test_not_found(self, caplog: pytest.LogCaptureFixture) -> None:
        logger = logging.getLogger("test_not_found")
        with caplog.at_level(logging.WARNING, logger=logger.name):
            file_not_found(logger, path="/missing.txt")
        assert "FILE_NOT_FOUND path=/missing.txt" in caplog.text

    def test_not_a_file(self, caplog: pytest.LogCaptureFixture) -> None:
        logger = logging.getLogger("test_not_a_file")
        with caplog.at_level(logging.WARNING, logger=logger.name):
            file_not_a_file(logger, path="/some/dir")
        assert "FILE_NOT_A_FILE path=/some/dir" in caplog.text

    def test_launch_failed(self, caplog: pytest.LogCaptureFixture) -> None:
        logger = logging.getLogger("test_launch_failed")
        with caplog.at_level(logging.ERROR, logger=logger.name):
            file_launch_failed(logger, path="/a.txt", error="no app")
        assert "FILE_LAUNCH_FAILED" in caplog.text

    def test_deleted(self, caplog: pytest.LogCaptureFixture) -> None:
        logger = logging.getLogger("test_deleted")
        with caplog.at_level(logging.INFO, logger=logger.name):
            file_deleted(logger, path="/a.txt")
        assert "FILE_DELETED path=/a.txt" in caplog.text

    def test_delete_failed(self, caplog: pytest.LogCaptureFixture) -> None:
        logger = logging.getLogger("test_delete_failed")
        with caplog.at_level(logging.ERROR, logger=logger.name):
            file_delete_failed(logger, path="/a.txt", error="read-only")
        assert "FILE_DELETE_FAILED" in caplog.text

    def test_launched(self, caplog: pytest.LogCaptureFixture) -> None:
        logger = logging.getLogger("test_launched")
        with caplog.at_level(logging.INFO, logger=logger.name):
            file_launched(logger, path="/a.txt", version="1.0", user="bob", args="-v")
        text = caplog.text
        assert "FILE_LAUNCHED" in text
        assert "path=/a.txt" in text
        assert 'version="1.0"' in text
        assert 'user="bob"' in text
        assert 'args="-v"' in text

    def test_launched_minimal(self, caplog: pytest.LogCaptureFixture) -> None:
        logger = logging.getLogger("test_launched_minimal")
        with caplog.at_level(logging.INFO, logger=logger.name):
            file_launched(logger, path="/a.txt")
        assert "FILE_LAUNCHED path=/a.txt" in caplog.text


# ---------------------------------------------------------------------------
# Workflow
# ---------------------------------------------------------------------------


class TestWorkflowEvents:
    def test_step(self, caplog: pytest.LogCaptureFixture) -> None:
        logger = logging.getLogger("test_wf_step")
        with caplog.at_level(logging.INFO, logger=logger.name):
            workflow_step(logger, index=1, total=3, action="open", result="ok")
        text = caplog.text
        assert "WORKFLOW_STEP" in text
        assert "index=1" in text
        assert "total=3" in text

    def test_step_failed(self, caplog: pytest.LogCaptureFixture) -> None:
        logger = logging.getLogger("test_wf_fail")
        with caplog.at_level(logging.WARNING, logger=logger.name):
            workflow_step_failed(logger, failmode="warn", action="open")
        assert "WORKFLOW_STEP_FAILED" in caplog.text

    def test_aborted(self, caplog: pytest.LogCaptureFixture) -> None:
        logger = logging.getLogger("test_wf_abort")
        with caplog.at_level(logging.ERROR, logger=logger.name):
            workflow_aborted(logger, reason="failmode=abort")
        assert "WORKFLOW_ABORTED" in caplog.text

    def test_processing_failed(self, caplog: pytest.LogCaptureFixture) -> None:
        logger = logging.getLogger("test_proc_fail")
        with caplog.at_level(logging.ERROR, logger=logger.name):
            processing_failed(logger, path="/a.txt", error="crash")
        assert "PROCESSING_FAILED" in caplog.text


# ---------------------------------------------------------------------------
# Commands
# ---------------------------------------------------------------------------


class TestCommandEvents:
    def test_timeout(self, caplog: pytest.LogCaptureFixture) -> None:
        logger = logging.getLogger("test_timeout")
        with caplog.at_level(logging.WARNING, logger=logger.name):
            command_timeout(logger, timeout_s=30, command="make test")
        assert "COMMAND_TIMEOUT" in caplog.text

    def test_exit(self, caplog: pytest.LogCaptureFixture) -> None:
        logger = logging.getLogger("test_exit")
        with caplog.at_level(logging.DEBUG, logger=logger.name):
            command_exit(logger, code=0, command="make test")
        assert "COMMAND_EXIT" in caplog.text

    def test_failed(self, caplog: pytest.LogCaptureFixture) -> None:
        logger = logging.getLogger("test_cmd_fail")
        with caplog.at_level(logging.ERROR, logger=logger.name):
            command_failed(logger, error="killed", command="make test")
        assert "COMMAND_FAILED" in caplog.text

    def test_output_success_logged_at_info(self, caplog: pytest.LogCaptureFixture) -> None:
        logger = logging.getLogger("test_cmd_out_ok")
        with caplog.at_level(logging.INFO, logger=logger.name):
            command_output(logger, code=0, command="make test", output="done\n")
        assert "COMMAND_OUTPUT code=0" in caplog.text
        assert 'command="make test"' in caplog.text

    def test_output_failure_logged_at_warning(self, caplog: pytest.LogCaptureFixture) -> None:
        logger = logging.getLogger("test_cmd_out_ko")
        with caplog.at_level(logging.INFO, logger=logger.name):
            command_output(logger, code=2, command="make test", output="boom\n")
        record = next(r for r in caplog.records if "COMMAND_OUTPUT" in r.getMessage())
        assert record.levelno == logging.WARNING

    def test_output_escapes_newlines_to_stay_single_line(
        self, caplog: pytest.LogCaptureFixture
    ) -> None:
        logger = logging.getLogger("test_cmd_out_esc")
        with caplog.at_level(logging.INFO, logger=logger.name):
            command_output(logger, code=0, command="probe", output="one\r\ntwo\nthree")
        assert 'output="one\\ntwo\\nthree"' in caplog.text
        # The rendered message itself contains no raw line break, so the
        # on-disk grammar stays a single line per event.
        assert all("\n" not in r.getMessage() for r in caplog.records)

    def test_output_round_trips_through_log_viewer_grammar(
        self, caplog: pytest.LogCaptureFixture
    ) -> None:
        from profiles.core.telemetry.diagnostics import DATE_FORMAT, LOG_FORMAT, SourceFilter
        from profiles.core.telemetry.log_viewer import parse_log_line

        logger = logging.getLogger("test_cmd_out_grammar")
        with caplog.at_level(logging.INFO, logger=logger.name):
            command_output(logger, code=0, command="probe.exe", output="line 1\nline 2")
        record = next(r for r in caplog.records if "COMMAND_OUTPUT" in r.getMessage())
        SourceFilter(source="TESTHOST").filter(record)
        line = logging.Formatter(fmt=LOG_FORMAT, datefmt=DATE_FORMAT).format(record)
        entry = parse_log_line(line)
        assert entry.level == "INFO"
        assert entry.event == "COMMAND_OUTPUT"
        assert 'output="line 1\\nline 2"' in entry.message

    def test_output_1999_chars_logged_whole_without_flag(
        self, caplog: pytest.LogCaptureFixture
    ) -> None:
        """Below the cap: full text, no truncated=true (boundary cap-1)."""
        logger = logging.getLogger("test_cmd_out_1999")
        payload = "x" * 1999
        with caplog.at_level(logging.INFO, logger=logger.name):
            command_output(logger, code=0, command="probe", output=payload)
        record = next(r for r in caplog.records if "COMMAND_OUTPUT" in r.getMessage())
        assert record.levelno == logging.INFO
        assert f'output="{payload}"' in record.getMessage()
        assert "truncated" not in record.getMessage()

    def test_output_exactly_2000_chars_not_truncated(
        self, caplog: pytest.LogCaptureFixture
    ) -> None:
        """At the cap: no truncation, no truncated=true (#268 §6 Review Focus 2)."""
        logger = logging.getLogger("test_cmd_out_2000")
        payload = "x" * 2000
        with caplog.at_level(logging.INFO, logger=logger.name):
            command_output(logger, code=0, command="probe", output=payload)
        record = next(r for r in caplog.records if "COMMAND_OUTPUT" in r.getMessage())
        assert record.levelno == logging.INFO
        assert f'output="{payload}"' in record.getMessage()
        assert "truncated" not in record.getMessage()

    def test_output_2001_chars_truncated_to_2000_with_flag(
        self, caplog: pytest.LogCaptureFixture
    ) -> None:
        """Over the cap: first 2000 chars kept, truncated=true appended."""
        logger = logging.getLogger("test_cmd_out_2001")
        kept = "x" * 2000
        with caplog.at_level(logging.INFO, logger=logger.name):
            command_output(logger, code=0, command="probe", output="x" * 2001)
        record = next(r for r in caplog.records if "COMMAND_OUTPUT" in r.getMessage())
        message = record.getMessage()
        assert f'output="{kept}" truncated=true' in message
        assert ("x" * 2001) + '"' not in message
        assert record.levelno == logging.INFO

    def test_output_truncation_applies_to_escaped_text(
        self, caplog: pytest.LogCaptureFixture
    ) -> None:
        """Newlines are escaped first; the cap applies to the escaped string."""
        logger = logging.getLogger("test_cmd_out_esc_cap")
        # 1500 raw chars (under the cap) inflate to 3000 escaped chars, so
        # only escaping-first explains the truncation.
        with caplog.at_level(logging.INFO, logger=logger.name):
            command_output(logger, code=0, command="probe", output="\n" * 1500)
        expected_escaped = "\\n" * 1000  # first 2000 chars of the escaped text
        record = next(r for r in caplog.records if "COMMAND_OUTPUT" in r.getMessage())
        assert f'output="{expected_escaped}" truncated=true' in record.getMessage()
        # The on-disk grammar stays a single line per event.
        assert all("\n" not in r.getMessage() for r in caplog.records)

    def test_truncated_output_success_still_info(self, caplog: pytest.LogCaptureFixture) -> None:
        logger = logging.getLogger("test_cmd_out_trunc_ok")
        with caplog.at_level(logging.INFO, logger=logger.name):
            command_output(logger, code=0, command="make test", output="y" * 5000)
        record = next(r for r in caplog.records if "COMMAND_OUTPUT" in r.getMessage())
        assert record.levelno == logging.INFO
        assert "truncated=true" in record.getMessage()

    def test_truncated_output_failure_still_warning(self, caplog: pytest.LogCaptureFixture) -> None:
        logger = logging.getLogger("test_cmd_out_trunc_ko")
        with caplog.at_level(logging.INFO, logger=logger.name):
            command_output(logger, code=3, command="make test", output="y" * 5000)
        record = next(r for r in caplog.records if "COMMAND_OUTPUT" in r.getMessage())
        assert record.levelno == logging.WARNING
        assert "truncated=true" in record.getMessage()

    def test_command_output_max_chars_constant(self) -> None:
        """The cap is exported as a module constant pinned to 2000."""
        assert COMMAND_OUTPUT_MAX_CHARS == 2000


# ---------------------------------------------------------------------------
# §8 sweep helpers — trace / degraded / file_exported / odoc_capture
# ---------------------------------------------------------------------------


class TestTrace:
    """TRACE — plain internal debug note, no key-value splitting (#268 §8)."""

    def test_shape_and_level(self, caplog: pytest.LogCaptureFixture) -> None:
        """component= and msg= both quoted, in that order, at DEBUG."""
        logger = logging.getLogger("test_trace_shape")
        with caplog.at_level(logging.DEBUG, logger=logger.name):
            trace(logger, component="workflow", message="Command spawned in background")
        record = caplog.records[0]
        assert record.levelno == logging.DEBUG
        assert record.getMessage() == (
            'TRACE component="workflow" msg="Command spawned in background"'
        )

    def test_escapes_newlines_in_msg(self, caplog: pytest.LogCaptureFixture) -> None:
        """Multi-line notes (e.g. str(exc) summaries) stay on one grammar-valid line."""
        logger = logging.getLogger("test_trace_escapes")
        with caplog.at_level(logging.DEBUG, logger=logger.name):
            trace(
                logger,
                component="columns",
                message="re.error: missing )\nunclosed at position 0",
            )
        record = caplog.records[0]
        assert "\n" not in record.getMessage()
        assert 'msg="re.error: missing )\\nunclosed at position 0"' in record.getMessage()


class TestDegraded:
    """DEGRADED — a degradation with its reason, single line (§8)."""

    def test_shape_and_level(self, caplog: pytest.LogCaptureFixture) -> None:
        logger = logging.getLogger("test_degraded_shape")
        with caplog.at_level(logging.WARNING, logger=logger.name):
            degraded(
                logger,
                component="odoc",
                operation="capture-pump",
                error="RuntimeError: boom",
            )
        record = caplog.records[0]
        assert record.levelno == logging.WARNING
        assert record.getMessage() == (
            'DEGRADED component="odoc" operation="capture-pump" error="RuntimeError: boom"'
        )

    def test_escapes_newlines_in_error(self, caplog: pytest.LogCaptureFixture) -> None:
        """Multi-line exception summaries stay on one grammar-valid line."""
        logger = logging.getLogger("test_degraded_escapes")
        with caplog.at_level(logging.WARNING, logger=logger.name):
            degraded(
                logger,
                component="columns",
                operation="extraction",
                error="re.error: missing )\nunclosed at position 0",
            )
        record = caplog.records[0]
        assert "\n" not in record.getMessage()
        assert 'error="re.error: missing )\\nunclosed at position 0"' in record.getMessage()


class TestFileExported:
    """FILE_EXPORTED — server-side CSV/image export result (§8)."""

    def test_ok_is_info(self, caplog: pytest.LogCaptureFixture) -> None:
        logger = logging.getLogger("test_file_exported_ok")
        with caplog.at_level(logging.INFO, logger=logger.name):
            file_exported(logger, kind="csv", path="/x/out.csv", status="ok")
        record = caplog.records[0]
        assert record.levelno == logging.INFO
        assert record.getMessage() == 'FILE_EXPORTED kind="csv" path=/x/out.csv status="ok"'

    def test_failed_is_error_with_reason(self, caplog: pytest.LogCaptureFixture) -> None:
        logger = logging.getLogger("test_file_exported_failed")
        with caplog.at_level(logging.ERROR, logger=logger.name):
            file_exported(
                logger, kind="image", path="/x/out.png", status="failed", error="disk full"
            )
        record = caplog.records[0]
        assert record.levelno == logging.ERROR
        assert record.getMessage() == (
            'FILE_EXPORTED kind="image" path=/x/out.png status="failed" error="disk full"'
        )

    def test_quotes_paths_with_spaces(self, caplog: pytest.LogCaptureFixture) -> None:
        logger = logging.getLogger("test_file_exported_spaces")
        with caplog.at_level(logging.INFO, logger=logger.name):
            file_exported(logger, kind="csv", path="/My Dir/out.csv", status="ok")
        assert 'FILE_EXPORTED kind="csv" path="/My Dir/out.csv" status="ok"' in caplog.text


class TestOdocCapture:
    """ODOC_CAPTURE — the macOS odoc capture flow (§8, issue #188)."""

    def test_armed_with_timeout(self, caplog: pytest.LogCaptureFixture) -> None:
        """Armed stage carries timeout_s; the redundant pid= is dropped (§5 owns it)."""
        logger = logging.getLogger("test_odoc_armed")
        with caplog.at_level(logging.INFO, logger=logger.name):
            odoc_capture(logger, stage="armed", timeout_s=1.5)
        record = caplog.records[0]
        assert record.levelno == logging.INFO
        assert record.getMessage() == 'ODOC_CAPTURE stage="armed" timeout_s=1.5'
        assert "pid=" not in record.getMessage()

    def test_done_with_count(self, caplog: pytest.LogCaptureFixture) -> None:
        logger = logging.getLogger("test_odoc_done")
        with caplog.at_level(logging.INFO, logger=logger.name):
            odoc_capture(logger, stage="done", count=3)
        record = caplog.records[0]
        assert record.levelno == logging.INFO
        assert record.getMessage() == 'ODOC_CAPTURE stage="done" count=3'

    def test_default_fields_omitted(self, caplog: pytest.LogCaptureFixture) -> None:
        """timeout_s renders only when > 0, count only when > 0 (pinned choice)."""
        logger = logging.getLogger("test_odoc_default")
        with caplog.at_level(logging.INFO, logger=logger.name):
            odoc_capture(logger, stage="armed")
        assert caplog.records[0].getMessage() == 'ODOC_CAPTURE stage="armed"'


# ---------------------------------------------------------------------------
# Grammar regression — parse a sample log line
# ---------------------------------------------------------------------------

GRAMMAR_RE = re.compile(
    r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2} - "
    r"(DEBUG|INFO|WARNING|ERROR)\s+ - "
    r"[\w._-]+: "
    r"([A-Z_]+)"
    r"(?: (\w+=\"[^\"]*\"|\w+=[^\s\"=]+|\d+\.\d+|\d+))*\s*$"
)


class TestGrammarRegression:
    def test_scan_complete_parses(self) -> None:
        line = '2026-08-29 13:01:15 - INFO  - HOST: SCAN_COMPLETE dir="base" ext="*" filter="" files=284 depth=10'
        m = GRAMMAR_RE.match(line)
        assert m is not None, f"Grammar failed: {line}"
        assert m.group(1) == "INFO"
        assert m.group(2) == "SCAN_COMPLETE"

    def test_app_started_parses(self) -> None:
        line = '2026-08-29 13:01:15 - INFO  - HOST: APP_STARTED pid=1234 version="1.0.0" headless=false'
        m = GRAMMAR_RE.match(line)
        assert m is not None, f"Grammar failed: {line}"

    def test_app_closed_parses(self) -> None:
        line = "2026-08-29 13:01:51 - INFO  - HOST: APP_CLOSED uptime_s=36"
        m = GRAMMAR_RE.match(line)
        assert m is not None, f"Grammar failed: {line}"
        assert m.group(2) == "APP_CLOSED"


# ---------------------------------------------------------------------------
# Context menu event helpers (added 2026-08-29)
# ---------------------------------------------------------------------------


class TestFileRevealed:
    def test_ok(self, caplog: pytest.LogCaptureFixture) -> None:
        logger = logging.getLogger("test_file_revealed_ok")
        caplog.set_level(logging.DEBUG, logger="test_file_revealed_ok")
        file_revealed(logger, path="/a.txt", status="ok")
        assert 'FILE_REVEALED path=/a.txt status="ok"' in caplog.text

    def test_failed(self, caplog: pytest.LogCaptureFixture) -> None:
        logger = logging.getLogger("test_file_revealed_failed")
        caplog.set_level(logging.DEBUG, logger="test_file_revealed_failed")
        file_revealed(logger, path="/a.txt", status="failed", error="denied")
        assert 'FILE_REVEALED path=/a.txt status="failed" error="denied"' in caplog.text


class TestExternalOpened:
    def test_folder_ok(self, caplog: pytest.LogCaptureFixture) -> None:
        logger = logging.getLogger("test_external_folder_ok")
        caplog.set_level(logging.DEBUG, logger="test_external_folder_ok")
        external_opened(logger, kind="folder", path="/abs/parent", status="ok")
        assert 'EXTERNAL_OPENED kind="folder" path=/abs/parent status="ok"' in caplog.text

    def test_terminal_failed(self, caplog: pytest.LogCaptureFixture) -> None:
        logger = logging.getLogger("test_external_terminal_failed")
        caplog.set_level(logging.DEBUG, logger="test_external_terminal_failed")
        external_opened(
            logger,
            kind="terminal",
            path="/abs/parent",
            status="failed",
            error="no shell",
        )
        assert (
            'EXTERNAL_OPENED kind="terminal" path=/abs/parent status="failed" error="no shell"'
            in caplog.text
        )

    def test_rejected_with_reason(self, caplog: pytest.LogCaptureFixture) -> None:
        logger = logging.getLogger("test_external_rejected")
        caplog.set_level(logging.DEBUG, logger="test_external_rejected")
        external_opened(
            logger,
            kind="folder",
            path="/abs/parent",
            status="rejected",
            reason="not_found",
        )
        assert (
            'EXTERNAL_OPENED kind="folder" path=/abs/parent status="rejected" reason="not_found"'
            in caplog.text
        )


class TestHashComputed:
    def test_ok_with_duration(self, caplog: pytest.LogCaptureFixture) -> None:
        logger = logging.getLogger("test_hash_ok")
        caplog.set_level(logging.INFO, logger="test_hash_ok")
        hash_computed(
            logger,
            algorithm="sha256",
            path="/a.bin",
            status="ok",
            duration_ms=12.5,
        )
        assert (
            'HASH_COMPUTED algorithm="sha256" path=/a.bin status="ok" duration_ms=12.500'
            in caplog.text
        )

    def test_failed(self, caplog: pytest.LogCaptureFixture) -> None:
        logger = logging.getLogger("test_hash_failed")
        caplog.set_level(logging.DEBUG, logger="test_hash_failed")
        hash_computed(
            logger,
            algorithm="md5",
            path="/a.bin",
            status="failed",
            error="permission denied",
        )
        assert (
            'HASH_COMPUTED algorithm="md5" path=/a.bin status="failed" error="permission denied"'
            in caplog.text
        )

    def test_rejected(self, caplog: pytest.LogCaptureFixture) -> None:
        logger = logging.getLogger("test_hash_rejected")
        caplog.set_level(logging.DEBUG, logger="test_hash_rejected")
        hash_computed(
            logger,
            algorithm="md5",
            path="/a.bin",
            status="rejected",
            reason="not_found",
        )
        assert (
            'HASH_COMPUTED algorithm="md5" path=/a.bin status="rejected" reason="not_found"'
            in caplog.text
        )


# ---------------------------------------------------------------------------
# Web client & bind telemetry
# ---------------------------------------------------------------------------


class TestWebClientEvents:
    def test_connected_with_user_agent(self, caplog: pytest.LogCaptureFixture) -> None:
        logger = logging.getLogger("test_web_client_ua")
        with caplog.at_level(logging.INFO, logger=logger.name):
            web_client(logger, ip="192.168.1.50", path="/api/system", user_agent="Mozilla/5.0")
        assert (
            'WEB_CLIENT event="connected" ip="192.168.1.50" path=/api/system ua="Mozilla/5.0"'
            in caplog.text
        )

    def test_connected_without_user_agent(self, caplog: pytest.LogCaptureFixture) -> None:
        logger = logging.getLogger("test_web_client_noua")
        with caplog.at_level(logging.INFO, logger=logger.name):
            web_client(logger, ip="192.168.1.50", path="/api/system")
        assert 'WEB_CLIENT event="connected" ip="192.168.1.50" path=/api/system' in caplog.text
        assert "ua=" not in caplog.text

    def test_connected_user_agent_capped_at_80(self, caplog: pytest.LogCaptureFixture) -> None:
        """A 120-char UA keeps exactly its first 80 chars, no marker (#268 §8)."""
        logger = logging.getLogger("test_web_client_ua_cap")
        ua_120 = "Mozilla/5.0 " + "z" * 108
        with caplog.at_level(logging.INFO, logger=logger.name):
            web_client(logger, ip="192.168.1.50", path="/api/system", user_agent=ua_120)
        record = next(r for r in caplog.records if "WEB_CLIENT" in r.getMessage())
        message = record.getMessage()
        assert f'ua="{ua_120[:80]}"' in message
        assert f'ua="{ua_120}"' not in message
        assert "truncated" not in message

    def test_connected_user_agent_at_80_unchanged(self, caplog: pytest.LogCaptureFixture) -> None:
        """An 80-char UA is emitted whole — at the cap is not truncation."""
        logger = logging.getLogger("test_web_client_ua_80")
        ua_80 = "y" * 80
        with caplog.at_level(logging.INFO, logger=logger.name):
            web_client(logger, ip="192.168.1.50", path="/api/system", user_agent=ua_80)
        record = next(r for r in caplog.records if "WEB_CLIENT" in r.getMessage())
        assert f'ua="{ua_80}"' in record.getMessage()

    def test_reconnected(self, caplog: pytest.LogCaptureFixture) -> None:
        logger = logging.getLogger("test_web_client_reconnected")
        with caplog.at_level(logging.INFO, logger=logger.name):
            web_client_reconnected(logger, ip="192.168.1.50", path="/api/notifications")
        assert (
            'WEB_CLIENT event="reconnected" ip="192.168.1.50" path=/api/notifications'
            in caplog.text
        )

    def test_left(self, caplog: pytest.LogCaptureFixture) -> None:
        logger = logging.getLogger("test_web_client_left")
        with caplog.at_level(logging.INFO, logger=logger.name):
            web_client_left(logger, ip="192.168.1.50", idle_s=135)
        assert 'WEB_CLIENT event="disconnected" ip="192.168.1.50" idle_s=135' in caplog.text


class TestToast:
    """TOAST — UI toasts mirrored to the log at DEBUG (issue #194)."""

    def test_server_source_with_applied(self, caplog: pytest.LogCaptureFixture) -> None:
        logger = logging.getLogger("test_toast_server")
        with caplog.at_level(logging.DEBUG, logger=logger.name):
            toast(
                logger,
                source="server",
                kind="config_handoff",
                message="Configuration 'X' applied by a new ProFiles launch",
                applied=True,
            )
        assert (
            "TOAST source=server kind=config_handoff applied=true "
            "msg=\"Configuration 'X' applied by a new ProFiles launch\"" in caplog.text
        )
        assert caplog.records[0].levelname == "DEBUG"

    def test_server_source_not_applied(self, caplog: pytest.LogCaptureFixture) -> None:
        logger = logging.getLogger("test_toast_server_failed")
        with caplog.at_level(logging.DEBUG, logger=logger.name):
            toast(
                logger,
                source="server",
                kind="config_handoff_failed",
                message="Could not apply 'X'",
                applied=False,
            )
        assert (
            "TOAST source=server kind=config_handoff_failed applied=false msg=\"Could not apply 'X'\""
            in caplog.text
        )

    def test_web_source_has_no_applied_part(self, caplog: pytest.LogCaptureFixture) -> None:
        logger = logging.getLogger("test_toast_web")
        with caplog.at_level(logging.DEBUG, logger=logger.name):
            toast(logger, source="web", kind="error", message="Failed to reload configuration")
        assert 'TOAST source=web kind=error msg="Failed to reload configuration"' in caplog.text
        assert "applied=" not in caplog.text

    def test_quoting_follows_house_rules(self, caplog: pytest.LogCaptureFixture) -> None:
        logger = logging.getLogger("test_toast_quoting")
        with caplog.at_level(logging.DEBUG, logger=logger.name):
            toast(logger, source="web", kind="info", message="Ready")
            toast(logger, source="web", kind="info", message="URL copied to clipboard.")
        assert "kind=info msg=Ready" in caplog.text
        assert 'msg="URL copied to clipboard."' in caplog.text


class TestBindChanged:
    def test_lan_on(self, caplog: pytest.LogCaptureFixture) -> None:
        logger = logging.getLogger("test_bind_lan")
        with caplog.at_level(logging.INFO, logger=logger.name):
            bind_changed(logger, host="0.0.0.0", lan=True)
        assert 'BIND_CHANGED host="0.0.0.0" lan=true' in caplog.text

    def test_lan_off(self, caplog: pytest.LogCaptureFixture) -> None:
        logger = logging.getLogger("test_bind_loopback")
        with caplog.at_level(logging.INFO, logger=logger.name):
            bind_changed(logger, host="127.0.0.1", lan=False)
        assert 'BIND_CHANGED host="127.0.0.1" lan=false' in caplog.text


class TestServerStarted:
    def test_emits_host_and_port(self, caplog: pytest.LogCaptureFixture) -> None:
        """host is quoted, port bare — the §9 grammar shape."""
        logger = logging.getLogger("test_server_started")
        with caplog.at_level(logging.INFO, logger=logger.name):
            server_started(logger, host="127.0.0.1", port=8088)
        assert 'SERVER_STARTED host="127.0.0.1" port=8088' in caplog.text

    def test_exported_from_telemetry_package(self) -> None:
        """server_started is re-exported on profiles.core.telemetry's public surface."""
        from profiles.core import telemetry

        assert "server_started" in telemetry.__all__
        assert telemetry.server_started is server_started
