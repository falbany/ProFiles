"""Tests for profiles.app — ProFileApp, main(), init_default_config.

Also tests profiles.__init__ package metadata and __main__ entry point.
"""

from __future__ import annotations

import os
import sys
from importlib.metadata import PackageNotFoundError
from pathlib import Path
from unittest.mock import MagicMock

import pytest
from packaging.version import Version

import profiles
from profiles.app import ProFileApp, init_default_config, main
from profiles.core.config.models import AppConfig, MachineConfiguration
from profiles.core.telemetry.diagnostics import default_log_path
from profiles.desktop.handoff import HandoffResult
from profiles.desktop.lifecycle import ServerStartError

# ── Package metadata (__init__.py) ──────────────────────────────────────────


def _vcs_version() -> str | None:
    """Return the hatch-vcs generated version, or None if not built."""
    try:
        from profiles._version import version

        return str(version)
    except ImportError:
        return None


class TestPackageMetadata:
    """profiles.__init__ exports version, author, license."""

    def test_version(self) -> None:
        vcs = _vcs_version()
        if vcs is not None:
            assert profiles.__version__ == vcs
        assert Version(profiles.__version__)  # valid PEP 440

    def test_version_uses_metadata_when_no_vcs_module(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setitem(sys.modules, "profiles._version", None)
        monkeypatch.setattr("importlib.metadata.version", lambda dist: "9.9.9-metadata")
        assert profiles._resolve_version() == "9.9.9-metadata"

    def test_version_last_resort_when_no_vcs_module(self, monkeypatch: pytest.MonkeyPatch) -> None:
        def _missing(dist: str) -> str:
            raise PackageNotFoundError(dist)

        monkeypatch.setattr("importlib.metadata.version", _missing)
        monkeypatch.setitem(sys.modules, "profiles._version", None)
        assert profiles._resolve_version() == "0.0.0-dev"

    def test_author(self) -> None:
        assert profiles.__author__ == "Florent ALBANY"

    def test_license(self) -> None:
        assert profiles.__license__ == "MIT"


# ── ProFileApp.__init__ ──────────────────────────────────────────────────


class TestProFileAppInit:
    """ProFileApp constructor with various arguments."""

    def test_default_construction(self) -> None:
        app = ProFileApp()
        assert app._config_path is None
        assert app._log_path == default_log_path()
        assert app._headless is False
        assert app._config is None
        assert app._logger is None

    def test_custom_config_path(self, tmp_path: Path) -> None:
        conf = tmp_path / ".profiles"
        app = ProFileApp(config_path=conf)
        assert app._config_path == conf

    def test_custom_log_path(self) -> None:
        app = ProFileApp(log_path="custom/log.txt")
        assert app._log_path == Path("custom/log.txt")

    def test_headless_mode(self) -> None:
        app = ProFileApp(headless=True)
        assert app._headless is True

    def test_config_path_str_conversion(self, tmp_path: Path) -> None:
        conf = tmp_path / ".profiles"
        app = ProFileApp(config_path=str(conf))
        assert app._config_path == conf


# ── ProFileApp._setup_logging ────────────────────────────────────────────


class TestSetupLogging:
    """_setup_logging configures and returns a logger."""

    def test_returns_logger(self, mocker) -> None:  # type: ignore[no-untyped-def]
        mocker.patch("profiles.app.get_hostname", return_value="HOST")
        mocker.patch("profiles.app.get_username", return_value="testuser")
        mock_configure = mocker.patch("profiles.app.configure_logger")
        app = ProFileApp()
        app._setup_logging()
        mock_configure.assert_called_once()
        args, kwargs = mock_configure.call_args
        assert kwargs["source"] == "testuser@HOST"
        assert kwargs["level"] == 20  # logging.INFO

    def test_installs_crash_hook(self, mocker) -> None:  # type: ignore[no-untyped-def]
        """_setup_logging installs the uncaught-exception hook on the logger."""
        import logging as logging_module

        mocker.patch("profiles.app.get_hostname", return_value="HOST")
        mocker.patch("profiles.app.get_username", return_value="testuser")
        logger = logging_module.getLogger("app_test_crash_hook")
        mocker.patch("profiles.app.configure_logger", return_value=logger)
        mock_hook = mocker.patch("profiles.app.install_crash_hook")
        app = ProFileApp()
        result = app._setup_logging()
        mock_hook.assert_called_once_with(result)


# ── ProFileApp._load_configuration ───────────────────────────────────────


class TestLoadConfiguration:
    """_load_configuration loads config or exits on error."""

    def test_loads_config_successfully(self, mocker, tmp_path) -> None:  # type: ignore[no-untyped-def]
        mocker.patch("profiles.app.configure_logger")
        resolved = tmp_path / ".profiles"
        # The file must exist: launch-time resolution flags a missing file
        # and exits before load_config is ever reached.
        resolved.write_text("", encoding="utf-8")
        mocker.patch("profiles.app.resolve_config_path", return_value=resolved)
        mock_load = mocker.patch("profiles.app.load_config")
        app = ProFileApp()
        mock_logger = mocker.MagicMock()
        app._load_configuration(mock_logger)
        mock_load.assert_called_once_with(resolved)

    def test_oserror_exits(self, mocker) -> None:  # type: ignore[no-untyped-def]
        mocker.patch("profiles.app.configure_logger")
        mocker.patch("profiles.app.load_config", side_effect=OSError("bad file"))
        app = ProFileApp()
        mock_logger = mocker.MagicMock()
        with pytest.raises(SystemExit) as exc:
            app._load_configuration(mock_logger)
        assert exc.value.code == 1

    def test_missing_config_emits_path_key(self, mocker, tmp_path) -> None:  # type: ignore[no-untyped-def]
        """Not-found exits; CONFIG_INVALID carries path= outside the quoted error."""
        mocker.patch("profiles.app.configure_logger")
        missing = tmp_path / ".profiles"
        mocker.patch("profiles.app.resolve_config_path", return_value=missing)
        app = ProFileApp()
        mock_logger = mocker.MagicMock()
        with pytest.raises(SystemExit) as exc:
            app._load_configuration(mock_logger)
        assert exc.value.code == 1
        text = " ".join(str(call.args[1]) for call in mock_logger.error.call_args_list)
        assert f"path={missing}" in text
        assert 'error="Config file not found"' in text

    def test_oserror_exits_with_path_key(self, mocker, tmp_path) -> None:  # type: ignore[no-untyped-def]
        """A load failure exits; CONFIG_INVALID carries path= as its own key."""
        mocker.patch("profiles.app.configure_logger")
        resolved = tmp_path / ".profiles"
        resolved.write_text("", encoding="utf-8")
        mocker.patch("profiles.app.resolve_config_path", return_value=resolved)
        mocker.patch("profiles.app.load_config", side_effect=OSError("bad file"))
        app = ProFileApp()
        mock_logger = mocker.MagicMock()
        with pytest.raises(SystemExit) as exc:
            app._load_configuration(mock_logger)
        assert exc.value.code == 1
        text = " ".join(str(call.args[1]) for call in mock_logger.error.call_args_list)
        assert f"path={resolved}" in text
        assert 'error="bad file"' in text

    def test_valueerror_exits(self, mocker) -> None:  # type: ignore[no-untyped-def]
        mocker.patch("profiles.app.configure_logger")
        mocker.patch("profiles.app.load_config", side_effect=ValueError("bad value"))
        app = ProFileApp()
        mock_logger = mocker.MagicMock()
        with pytest.raises(SystemExit) as exc:
            app._load_configuration(mock_logger)
        assert exc.value.code == 1


# ── ProFileApp.run_headless ──────────────────────────────────────────────


class TestRunHeadless:
    """ProFileApp.run_headless — headless file launching."""

    def test_with_valid_file(self, tmp_path: Path, mocker) -> None:  # type: ignore[no-untyped-def]
        f = tmp_path / "test.mttl"
        f.write_text("", encoding="utf-8")
        mocker.patch("profiles.app.configure_logger")
        mocker.patch("profiles.app.load_config", return_value=MagicMock(verbose="INFO"))
        mocker.patch(
            "profiles.core.actions.launch_selected_file",
            return_value=mocker.MagicMock(
                status=profiles.core.actions.ActionStatus.SUCCESS,
                message="ok",
                path=f,
            ),
        )

        app = ProFileApp()
        app._logger = mocker.MagicMock()
        app._config = mocker.MagicMock()
        exit_code = app.run_headless(file_path=f)
        assert exit_code == 0

    def test_file_not_found(self, mocker) -> None:  # type: ignore[no-untyped-def]
        mocker.patch("profiles.app.configure_logger")
        mocker.patch("profiles.app.load_config", return_value=MagicMock(verbose="INFO"))

        app = ProFileApp()
        app._logger = mocker.MagicMock()
        app._config = mocker.MagicMock()
        exit_code = app.run_headless(file_path=Path("C:/nonexistent_xyz.mttl"))
        assert exit_code == 1

    def test_scan_recursion_derives_from_depth(self, tmp_path: Path, mocker) -> None:  # type: ignore[no-untyped-def]
        """No key and default depth 10 → recursive launch scan (#253)."""
        (tmp_path / "top.mttl").write_text("", encoding="utf-8")
        mocker.patch("profiles.app.configure_logger")
        mocker.patch("profiles.app.load_config", return_value=MagicMock(verbose="INFO"))
        scan_spy = mocker.patch("profiles.app.scan_and_process", return_value=[])
        mocker.patch("profiles.core.actions.launch_selected_file")

        app = ProFileApp()
        app._logger = mocker.MagicMock()
        app._config = AppConfig(
            search_dir=str(tmp_path),
            skip_config_prompt=True,
            configurations=[MachineConfiguration(scan=(str(tmp_path),))],
        )
        exit_code = app.run_headless()
        assert exit_code == 0
        kwargs = scan_spy.call_args.kwargs
        assert kwargs["recursive"] is True  # default depth 10 > 1

    def test_scan_depth_one_is_flat(self, tmp_path: Path, mocker) -> None:  # type: ignore[no-untyped-def]
        """``max_search_depth: 1`` → flat launch scan (#253)."""
        mocker.patch("profiles.app.configure_logger")
        mocker.patch("profiles.app.load_config", return_value=MagicMock(verbose="INFO"))
        scan_spy = mocker.patch("profiles.app.scan_and_process", return_value=[])
        mocker.patch("profiles.core.actions.launch_selected_file")

        app = ProFileApp()
        app._logger = mocker.MagicMock()
        app._config = AppConfig(
            search_dir=str(tmp_path),
            skip_config_prompt=True,
            configurations=[MachineConfiguration(scan=(str(tmp_path),), max_search_depth=1)],
        )
        exit_code = app.run_headless()
        assert exit_code == 0
        kwargs = scan_spy.call_args.kwargs
        assert kwargs["recursive"] is False  # depth 1 = directory only

    def test_launch_fails(self, tmp_path: Path, mocker) -> None:  # type: ignore[no-untyped-def]
        f = tmp_path / "fail.mttl"
        f.write_text("", encoding="utf-8")
        mocker.patch("profiles.app.configure_logger")
        mocker.patch("profiles.app.load_config", return_value=MagicMock(verbose="INFO"))
        mocker.patch(
            "profiles.core.actions.launch_selected_file",
            return_value=mocker.MagicMock(
                status=profiles.core.actions.ActionStatus.FAILED,
                message="boom",
                path=f,
            ),
        )

        app = ProFileApp()
        app._logger = mocker.MagicMock()
        app._config = mocker.MagicMock()
        exit_code = app.run_headless(file_path=f)
        assert exit_code == 1

    def test_without_file_scans_directories(self, mocker) -> None:  # type: ignore[no-untyped-def]
        mocker.patch("profiles.app.configure_logger")
        mocker.patch("profiles.app.load_config", return_value=MagicMock(verbose="INFO"))
        from profiles.core.processing.scanner import ScannedFile

        mocker.patch(
            "profiles.app.scan_and_process",
            return_value=[
                ScannedFile("a.mttl", "1.0", Path("a.mttl")),
                ScannedFile("b.mttl", "2.0", Path("b.mttl")),
            ],
        )
        mocker.patch(
            "profiles.core.actions.launch_selected_file",
            return_value=mocker.MagicMock(
                status=profiles.core.actions.ActionStatus.SUCCESS,
                message="ok",
                path=None,
            ),
        )

        app = ProFileApp()
        app._logger = mocker.MagicMock()
        app._config = mocker.MagicMock()
        app._config.configurations = [
            mocker.MagicMock(directory="M:/tests"),
        ]
        app._config.extensions = [".mttl"]
        exit_code = app.run_headless()
        assert exit_code == 0

    def test_without_file_empty_configs(self, mocker) -> None:  # type: ignore[no-untyped-def]
        mocker.patch("profiles.app.configure_logger")

        app = ProFileApp()
        app._logger = mocker.MagicMock()
        app._config = mocker.MagicMock()
        app._config.configurations = []
        app._config.extensions = []
        exit_code = app.run_headless()
        assert exit_code == 0


# ── ProFileApp.run (GUI mode) ────────────────────────────────────────────


class TestRun:
    """ProFileApp.run — lifecycle orchestration (web/headless branches)."""

    def test_headless_branch_calls_run_headless(self, mocker) -> None:  # type: ignore[no-untyped-def]
        mocker.patch("profiles.app.configure_logger")
        mock_config = mocker.MagicMock()
        mock_config.verbose = "INFO"
        mocker.patch("profiles.app.load_config", return_value=mock_config)
        mock_run_headless = mocker.patch.object(ProFileApp, "run_headless", return_value=0)

        app = ProFileApp(headless=True)
        with pytest.raises(SystemExit):
            app.run()
        mock_run_headless.assert_called_once()

    def test_run_routes_to_web_gui(self, mocker) -> None:  # type: ignore[no-untyped-def]
        """The web GUI is the only interactive backend — run() routes to it."""
        mocker.patch("profiles.app.configure_logger")
        mock_config = mocker.MagicMock()
        mock_config.verbose = "INFO"
        mocker.patch("profiles.app.load_config", return_value=mock_config)
        mock_run_web_gui = mocker.patch.object(ProFileApp, "_run_web_gui")

        app = ProFileApp()
        app.run()

        mock_run_web_gui.assert_called_once()

    def test_launch_web_backend_calls_desktop(self, mocker) -> None:  # type: ignore[no-untyped-def]
        """_run_web_gui opens the PyWebView desktop shell on the default port/host."""
        mock_launch = mocker.patch("profiles.desktop.launcher.launch_desktop_window")

        app = ProFileApp(headless=False)
        app._config = AppConfig(title="Test Bench")
        app._run_web_gui()

        mock_launch.assert_called_once_with(app._config, port=8088, host="127.0.0.1")

    def test_web_gui_startup_failure_exits_cleanly(self, mocker, capsys) -> None:  # type: ignore[no-untyped-def]
        """An unresolvable collision exits 1 with an actionable message, no traceback.

        Even the fallback port could not be bound — the kill hint is
        documentation for manual intervention, nothing is ever killed.
        """
        mocker.patch("profiles.app.configure_logger")
        mock_config = mocker.MagicMock()
        mock_config.verbose = "INFO"
        mocker.patch("profiles.app.load_config", return_value=mock_config)
        mocker.patch(
            "profiles.desktop.launcher.launch_desktop_window",
            side_effect=ServerStartError("ProFiles server failed to start: boom"),
        )
        mocker.patch("profiles.desktop.handoff.forward_config_to_running_instance")
        mocker.patch("profiles.desktop.lifecycle.find_available_port", return_value=8099)

        app = ProFileApp()
        app._config = mock_config
        with pytest.raises(SystemExit) as excinfo:
            app._run_web_gui()

        assert excinfo.value.code == 1
        err = capsys.readouterr().err
        # The fix must be copy-pasteable, not a vague "stop the other instance"
        assert "kill $(lsof -ti:8099 -sTCP:LISTEN)" in err
        assert "another process is already using this port" in err.lower()


class TestRunAppStarted:
    """run() emits exactly one APP_STARTED per process, in every mode (#268 §5).

    Today only headless-with-file emits it (gated inside run_headless);
    the contract under #268 §5 is: pid first, emitted once from the
    common path — GUI, server-only AND headless runs all get it.
    """

    @staticmethod
    def _patch_run_environment(mocker) -> MagicMock:  # type: ignore[no-untyped-def]
        """Make run() cheap and isolate its APP_STARTED emission."""
        mocker.patch("profiles.app.configure_logger")
        config = mocker.MagicMock()
        config.verbose = "INFO"
        mocker.patch("profiles.app.load_config", return_value=config)
        return mocker.patch("profiles.app.events.app_started")

    def test_gui_run_emits_once(self, mocker) -> None:  # type: ignore[no-untyped-def]
        mocker.patch.object(ProFileApp, "_run_web_gui")
        mock_app_started = self._patch_run_environment(mocker)

        app = ProFileApp()
        app.run()

        assert mock_app_started.call_count == 1
        kwargs = mock_app_started.call_args.kwargs
        assert kwargs["pid"] == os.getpid()
        assert kwargs["headless"] is False
        assert kwargs["version"] is app._config.release
        assert app._started_at is not None  # uptime anchor for APP_CLOSED

    def test_server_only_run_emits_once(self, mocker) -> None:  # type: ignore[no-untyped-def]
        mocker.patch.object(ProFileApp, "_run_server_only")
        mock_app_started = self._patch_run_environment(mocker)

        app = ProFileApp(server_only=True)
        app.run()

        assert mock_app_started.call_count == 1
        kwargs = mock_app_started.call_args.kwargs
        assert kwargs["pid"] == os.getpid()
        assert kwargs["headless"] is False

    def test_headless_run_emits_once(self, mocker) -> None:  # type: ignore[no-untyped-def]
        mocker.patch.object(ProFileApp, "run_headless", return_value=0)
        mock_app_started = self._patch_run_environment(mocker)

        app = ProFileApp(headless=True)
        with pytest.raises(SystemExit):
            app.run()

        assert mock_app_started.call_count == 1
        kwargs = mock_app_started.call_args.kwargs
        assert kwargs["pid"] == os.getpid()
        assert kwargs["headless"] is True

    def test_headless_with_file_emits_once(self, mocker, tmp_path: Path) -> None:  # type: ignore[no-untyped-def]
        """The historical headless-with-file path emits APP_STARTED exactly once."""
        f = tmp_path / "test.mttl"
        f.write_text("", encoding="utf-8")
        mocker.patch("profiles.app.configure_logger")
        mocker.patch("profiles.app.load_config", return_value=MagicMock(verbose="INFO"))
        mocker.patch(
            "profiles.core.actions.launch_selected_file",
            return_value=mocker.MagicMock(
                status=profiles.core.actions.ActionStatus.SUCCESS,
                message="ok",
                path=f,
            ),
        )
        mock_app_started = mocker.patch("profiles.app.events.app_started")

        app = ProFileApp(headless=True)
        with pytest.raises(SystemExit):
            app.run(file=str(f))

        assert mock_app_started.call_count == 1

    def test_run_headless_direct_never_emits(self, mocker, tmp_path: Path) -> None:  # type: ignore[no-untyped-def]
        """APP_STARTED is run()'s job — run_headless must not re-emit it."""
        f = tmp_path / "test.mttl"
        f.write_text("", encoding="utf-8")
        mocker.patch("profiles.app.configure_logger")
        mocker.patch("profiles.app.load_config", return_value=MagicMock(verbose="INFO"))
        mocker.patch(
            "profiles.core.actions.launch_selected_file",
            return_value=mocker.MagicMock(
                status=profiles.core.actions.ActionStatus.SUCCESS,
                message="ok",
                path=f,
            ),
        )
        mock_app_started = mocker.patch("profiles.app.events.app_started")

        app = ProFileApp(headless=True)
        app._logger = mocker.MagicMock()
        app._config = mocker.MagicMock()
        exit_code = app.run_headless(file_path=f)

        assert exit_code == 0
        mock_app_started.assert_not_called()


class TestRunAppClosed:
    """Every mode's exit path emits exactly one APP_CLOSED (#268 §7).

    ``uptime_s`` is measured from the APP_STARTED monotonic anchor
    captured on the common ``run()`` path; a process that exits before
    APP_STARTED fired (configuration failure) logs nothing. On the
    headless path the emission must land BEFORE the ``finally`` flushes
    and closes the log handlers, or the line never reaches profiles.log.
    """

    @staticmethod
    def _patch_run_environment(mocker) -> MagicMock:  # type: ignore[no-untyped-def]
        """Make run() cheap and isolate its APP_CLOSED emission."""
        mocker.patch("profiles.app.configure_logger")
        config = mocker.MagicMock()
        config.verbose = "INFO"
        mocker.patch("profiles.app.load_config", return_value=config)
        return mocker.patch("profiles.app.events.app_closed")

    def test_gui_shutdown_emits_once(self, mocker) -> None:  # type: ignore[no-untyped-def]
        mocker.patch("profiles.desktop.launcher.launch_desktop_window")
        mock_app_closed = self._patch_run_environment(mocker)

        app = ProFileApp()
        app.run()

        assert mock_app_closed.call_count == 1
        uptime = mock_app_closed.call_args.kwargs["uptime_s"]
        assert isinstance(uptime, float)
        assert 0 <= uptime < 60

    def test_server_only_shutdown_emits_once(self, mocker) -> None:  # type: ignore[no-untyped-def]
        mock_server_cls = mocker.patch("profiles.desktop.lifecycle.BackgroundServer")
        mock_server_cls.return_value.is_running = False
        mock_server_cls.return_value.port = 8088
        mock_server_cls.return_value.host = "127.0.0.1"
        mock_app_closed = self._patch_run_environment(mocker)

        app = ProFileApp(server_only=True)
        app.run()

        assert mock_app_closed.call_count == 1
        uptime = mock_app_closed.call_args.kwargs["uptime_s"]
        assert isinstance(uptime, float)
        assert 0 <= uptime < 60

    def test_headless_shutdown_emits_once(self, mocker) -> None:  # type: ignore[no-untyped-def]
        mocker.patch.object(ProFileApp, "run_headless", return_value=0)
        mock_app_closed = self._patch_run_environment(mocker)

        app = ProFileApp(headless=True)
        with pytest.raises(SystemExit):
            app.run()

        assert mock_app_closed.call_count == 1
        uptime = mock_app_closed.call_args.kwargs["uptime_s"]
        assert isinstance(uptime, float)
        assert 0 <= uptime < 60

    def test_headless_emits_before_handler_flush(self, mocker) -> None:  # type: ignore[no-untyped-def]
        """APP_CLOSED must reach the live handlers before the finally closes them."""
        logger = mocker.MagicMock()
        handler = mocker.MagicMock()
        logger.handlers = [handler]
        mocker.patch("profiles.app.configure_logger", return_value=logger)
        config = mocker.MagicMock()
        config.verbose = "INFO"
        mocker.patch("profiles.app.load_config", return_value=config)
        mocker.patch.object(ProFileApp, "run_headless", return_value=0)
        mock_app_closed = mocker.patch("profiles.app.events.app_closed")

        manager = mocker.MagicMock()
        manager.attach_mock(mock_app_closed, "app_closed")
        manager.attach_mock(handler, "handler")

        app = ProFileApp(headless=True)
        with pytest.raises(SystemExit):
            app.run()

        tracked_names = [name for name, _args, _kwargs in manager.mock_calls]
        assert tracked_names[0] == "app_closed"
        assert "handler.flush" in tracked_names

    def test_server_only_unresolvable_start_emits_once(self, mocker) -> None:  # type: ignore[no-untyped-def]
        """Even the fatal server-start tail (SystemExit 1) has emitted APP_CLOSED."""
        mock_server_cls = mocker.patch("profiles.desktop.lifecycle.BackgroundServer")
        mock_server_cls.return_value.is_running = False
        mock_server_cls.return_value.start.side_effect = ServerStartError("busy")
        mocker.patch(
            "profiles.desktop.handoff.forward_config_to_running_instance",
            return_value=HandoffResult(status="owner_not_profiles"),
        )
        mocker.patch("profiles.desktop.lifecycle.find_available_port", return_value=8127)
        mock_app_closed = self._patch_run_environment(mocker)

        app = ProFileApp(server_only=True)
        with pytest.raises(SystemExit):
            app.run()

        assert mock_app_closed.call_count == 1
        assert mock_app_closed.call_args.kwargs["uptime_s"] >= 0

    def test_exit_before_app_started_is_silent(self, mocker) -> None:  # type: ignore[no-untyped-def]
        """A config-failure exit (before APP_STARTED) logs no APP_CLOSED."""
        mocker.patch("profiles.app.configure_logger")
        mocker.patch("profiles.app.load_config", side_effect=ValueError("bad value"))
        mock_app_closed = mocker.patch("profiles.app.events.app_closed")

        app = ProFileApp(headless=True)
        with pytest.raises(SystemExit):
            app.run()

        mock_app_closed.assert_not_called()
        assert app._started_at is None

    def test_gui_fallback_port_success_emits_once(self, mocker, tmp_path: Path) -> None:  # type: ignore[no-untyped-def]
        """A fallback-port window run is a normal GUI exit: one APP_CLOSED.

        Given: the first launch attempt hits a busy port, the handoff
            fails (foreign owner), and the fallback-port launch succeeds
        When: the window runs and closes normally
        Then: exactly one APP_CLOSED is emitted on that exit tail
        """
        mocker.patch(
            "profiles.desktop.launcher.launch_desktop_window",
            side_effect=[ServerStartError("busy"), None],
        )
        mocker.patch(
            "profiles.desktop.handoff.forward_config_to_running_instance",
            return_value=HandoffResult(status="owner_not_profiles"),
        )
        mocker.patch("profiles.desktop.lifecycle.find_available_port", return_value=8123)
        mock_app_closed = self._patch_run_environment(mocker)

        config_path = tmp_path / ".profiles"
        config_path.write_text("defaults:\n  title: T\n", encoding="utf-8")
        app = ProFileApp(config_path=config_path)
        app.run()

        assert mock_app_closed.call_count == 1
        assert mock_app_closed.call_args.kwargs["uptime_s"] >= 0


class TestWebGuiBusyPortResolution:
    """_run_web_gui never dies on a busy port: handoff first, free port second.

    Issue #4: double-clicking a .profiles while ProFiles runs must end
    with that config usable — either applied to the running instance
    (exit 0) or opened on the next free port.
    """

    def _app(self, tmp_path: Path, mocker) -> ProFileApp:  # type: ignore[no-untyped-def]
        config_path = tmp_path / ".profiles"
        config_path.write_text("defaults:\n  title: T\n", encoding="utf-8")
        app = ProFileApp(config_path=config_path)
        app._config = mocker.MagicMock()
        return app

    def test_handoff_success_applies_config_and_exits_zero(self, mocker, tmp_path, capsys) -> None:  # type: ignore[no-untyped-def]
        mock_launch = mocker.patch(
            "profiles.desktop.launcher.launch_desktop_window",
            side_effect=ServerStartError("busy"),
        )
        mock_forward = mocker.patch(
            "profiles.desktop.handoff.forward_config_to_running_instance",
            return_value=HandoffResult(status="handed_off"),
        )

        app = self._app(tmp_path, mocker)
        app._run_web_gui(port=8088)  # must NOT raise

        mock_launch.assert_called_once()  # no second window was opened
        mock_forward.assert_called_once_with(8088, app._config_path)
        out = capsys.readouterr().out
        assert "applied to the ProFiles instance already running on port 8088" in out

    def test_foreign_owner_restarts_on_fallback_port(self, mocker, tmp_path, capsys) -> None:  # type: ignore[no-untyped-def]
        mock_launch = mocker.patch(
            "profiles.desktop.launcher.launch_desktop_window",
            side_effect=[ServerStartError("busy"), None],
        )
        mocker.patch(
            "profiles.desktop.handoff.forward_config_to_running_instance",
            return_value=HandoffResult(status="owner_not_profiles", detail="handshake"),
        )
        mocker.patch("profiles.desktop.lifecycle.find_available_port", return_value=8123)

        app = self._app(tmp_path, mocker)
        app._run_web_gui(port=8088)

        assert mock_launch.call_count == 2
        assert mock_launch.call_args.kwargs["port"] == 8123
        out = capsys.readouterr().out
        assert "Port 8088 is busy" in out
        assert "free port 8123" in out

    def test_handoff_http_failure_still_falls_back_to_free_port(self, mocker, tmp_path) -> None:  # type: ignore[no-untyped-def]
        """A confirmed ProFiles owner that rejects the forward must not
        kill the launch — fall through to the free-port case."""
        mock_launch = mocker.patch(
            "profiles.desktop.launcher.launch_desktop_window",
            side_effect=[ServerStartError("busy"), None],
        )
        mocker.patch(
            "profiles.desktop.handoff.forward_config_to_running_instance",
            return_value=HandoffResult(status="handoff_failed", detail="rejected"),
        )
        mocker.patch("profiles.desktop.lifecycle.find_available_port", return_value=8124)

        app = self._app(tmp_path, mocker)
        app._run_web_gui(port=8088)

        assert mock_launch.call_count == 2
        assert mock_launch.call_args.kwargs["port"] == 8124

    def test_no_resolved_config_skips_handoff(self, mocker, tmp_path) -> None:  # type: ignore[no-untyped-def]
        mock_launch = mocker.patch(
            "profiles.desktop.launcher.launch_desktop_window",
            side_effect=[ServerStartError("busy"), None],
        )
        mock_forward = mocker.patch("profiles.desktop.handoff.forward_config_to_running_instance")
        mocker.patch("profiles.desktop.lifecycle.find_available_port", return_value=8125)

        app = ProFileApp()  # config_path is None: nothing to forward
        app._config = mocker.MagicMock()
        app._run_web_gui(port=8088)

        mock_forward.assert_not_called()
        assert mock_launch.call_args.kwargs["port"] == 8125

    def test_folder_search_source_is_never_handed_off(self, mocker, tmp_path) -> None:  # type: ignore[no-untyped-def]
        """Issue #188: a cwd/launcher-resolved config must not be forwarded.

        The folder search resolves whatever literal config name it finds
        first — not necessarily a file the user meant to open — so the
        honest fallback is a separate instance on a free port instead of
        silently swapping the running instance's configuration.
        """
        mock_launch = mocker.patch(
            "profiles.desktop.launcher.launch_desktop_window",
            side_effect=[ServerStartError("busy"), None],
        )
        mock_forward = mocker.patch("profiles.desktop.handoff.forward_config_to_running_instance")
        mocker.patch("profiles.desktop.lifecycle.find_available_port", return_value=8128)

        app = self._app(tmp_path, mocker)
        app._launch_source = "cwd"  # folder-search resolution (LaunchServices launch)
        app._run_web_gui(port=8088)

        mock_forward.assert_not_called()
        assert mock_launch.call_args.kwargs["port"] == 8128

    def test_document_and_explicit_sources_still_hand_off(self, mocker, tmp_path) -> None:  # type: ignore[no-untyped-def]
        """Documents (--config or a double-clicked file) are forwardable."""
        for source in ("document", "explicit"):
            mocker.patch(
                "profiles.desktop.launcher.launch_desktop_window",
                side_effect=[ServerStartError("busy"), None],
            )
            mock_forward = mocker.patch(
                "profiles.desktop.handoff.forward_config_to_running_instance",
                return_value=HandoffResult(status="handed_off"),
            )
            app = self._app(tmp_path, mocker)
            app._launch_source = source
            app._run_web_gui(port=8088)
            mock_forward.assert_called_once_with(8088, app._config_path)

    def test_nothing_is_ever_killed_automatically(self, mocker, tmp_path) -> None:  # type: ignore[no-untyped-def]
        """The kill hint exists only in the final error path; the busy-port
        resolution itself must not terminate any process."""
        mock_kill_command = mocker.patch("profiles.app._stop_port_owner_command")
        mocker.patch(
            "profiles.desktop.launcher.launch_desktop_window",
            side_effect=[ServerStartError("busy"), None],
        )
        mocker.patch(
            "profiles.desktop.handoff.forward_config_to_running_instance",
            return_value=HandoffResult(status="owner_not_profiles"),
        )
        mocker.patch("profiles.desktop.lifecycle.find_available_port", return_value=8126)

        app = self._app(tmp_path, mocker)
        app._run_web_gui(port=8088)

        mock_kill_command.assert_not_called()


class TestServerOnlyBusyPortResolution:
    """_run_server_only mirrors the web GUI: handoff, then a free port."""

    def test_foreign_owner_restarts_on_fallback_port(self, mocker, tmp_path, capsys) -> None:  # type: ignore[no-untyped-def]
        mock_server_cls = mocker.patch("profiles.desktop.lifecycle.BackgroundServer")
        mock_server_cls.return_value.is_running = False
        mock_server_cls.return_value.start.side_effect = [
            ServerStartError("busy"),
            None,
        ]
        mocker.patch(
            "profiles.desktop.handoff.forward_config_to_running_instance",
            return_value=HandoffResult(status="owner_not_profiles"),
        )
        mocker.patch("profiles.desktop.lifecycle.find_available_port", return_value=8127)

        app = ProFileApp(config_path=tmp_path / ".profiles")
        app._config = mocker.MagicMock()
        app._run_server_only(port=8088)

        assert mock_server_cls.call_count == 2
        assert mock_server_cls.call_args.kwargs["port"] == 8127
        out = capsys.readouterr().out
        assert "free port 8127" in out

    def test_handoff_success_exits_without_second_server(self, mocker, tmp_path) -> None:  # type: ignore[no-untyped-def]
        mock_server_cls = mocker.patch("profiles.desktop.lifecycle.BackgroundServer")
        mock_server_cls.return_value.is_running = False
        mock_server_cls.return_value.start.side_effect = ServerStartError("busy")
        mock_forward = mocker.patch(
            "profiles.desktop.handoff.forward_config_to_running_instance",
            return_value=HandoffResult(status="handed_off"),
        )

        app = ProFileApp(config_path=tmp_path / ".profiles")
        app._config = mocker.MagicMock()
        app._run_server_only(port=8088)

        mock_forward.assert_called_once()
        assert mock_server_cls.call_count == 1


class TestServerOnlyBanner:
    """The console banner must not advertise LAN URLs on a loopback bind."""

    def test_loopback_bind_prints_local_only(self, mocker, tmp_path, capsys) -> None:  # type: ignore[no-untyped-def]
        mock_server_cls = mocker.patch("profiles.desktop.lifecycle.BackgroundServer")
        mock_server_cls.return_value.is_running = False
        mock_server_cls.return_value.port = 8088
        mock_server_cls.return_value.host = "127.0.0.1"
        app = ProFileApp(config_path=tmp_path / ".profiles", host="127.0.0.1")
        app._config = mocker.MagicMock()
        app._run_server_only(port=8088)
        out = capsys.readouterr().out
        assert "Local:  http://127.0.0.1:8088" in out
        assert "Network:" not in out
        assert "Access from other PCs" not in out

    def test_wildcard_bind_prints_network_url(self, mocker, tmp_path, capsys) -> None:  # type: ignore[no-untyped-def]
        mocker.patch("profiles.utils.network.get_local_ip", return_value="192.0.2.7")
        mock_server_cls = mocker.patch("profiles.desktop.lifecycle.BackgroundServer")
        mock_server_cls.return_value.is_running = False
        mock_server_cls.return_value.port = 8088
        mock_server_cls.return_value.host = "0.0.0.0"
        app = ProFileApp(config_path=tmp_path / ".profiles", host="0.0.0.0")
        app._config = mocker.MagicMock()
        app._run_server_only(port=8088)
        out = capsys.readouterr().out
        assert "Local:  http://127.0.0.1:8088" in out
        assert "Network: http://192.0.2.7:8088" in out
        assert "Access from other PCs" in out


class TestStopPortOwnerCommand:
    """_stop_port_owner_command - the advice embedded in startup errors."""

    def test_includes_port_and_a_kill_verb(self) -> None:
        from profiles.app import _stop_port_owner_command

        cmd = _stop_port_owner_command(8088)
        assert "8088" in cmd
        assert cmd.split()[0] in {"kill", "taskkill", "for"}

    def test_filters_to_listeners_only(self) -> None:
        """Client connections are not what blocks a bind - don't invite killing them."""
        from profiles.app import _stop_port_owner_command

        cmd = _stop_port_owner_command(8088)
        if sys.platform != "win32":
            assert "-sTCP:LISTEN" in cmd

    def test_uses_windows_syntax_on_windows(self, mocker) -> None:  # type: ignore[no-untyped-def]
        from profiles.app import _stop_port_owner_command

        mocker.patch("profiles.app.sys.platform", "win32")
        cmd = _stop_port_owner_command(8088)
        assert "netstat" in cmd
        assert "taskkill" in cmd


# ── init_default_config ─────────────────────────────────────────────────────


class TestInitDefaultConfig:
    """init_default_config — generates default .profiles file."""

    def test_creates_file_from_template(self, tmp_path: Path) -> None:
        """Uses the canonical YAML template from config_template module."""
        dest = tmp_path / "output"
        dest.mkdir()
        result = init_default_config(dest)
        assert result.exists()
        assert result.name == ".profiles"
        content = result.read_text(encoding="utf-8")
        # Verify the canonical template content
        assert "ProFiles" in content
        assert "configs:" in content

    def test_existing_file_exits(self, tmp_path: Path) -> None:
        conf = tmp_path / ".profiles"
        conf.write_text("existing", encoding="utf-8")
        with pytest.raises(SystemExit):
            init_default_config(dest=tmp_path)

    def test_default_dest_is_cwd(self, tmp_path: Path, monkeypatch) -> None:
        """Default dest (dest=None) uses CWD."""
        monkeypatch.chdir(tmp_path)
        result = init_default_config()
        assert result == tmp_path / ".profiles"
        assert result.exists()

    def test_delegates_to_write_starter_config(self, tmp_path: Path, mocker) -> None:
        """init_default_config delegates writing to write_starter_config."""
        from profiles.core.actions import ActionResult, ActionStatus

        target = tmp_path / ".profiles"
        mock_writer = mocker.patch(
            "profiles.core.actions.write_starter_config",
            return_value=ActionResult(
                status=ActionStatus.SUCCESS,
                message="written",
                path=target,
            ),
        )

        result = init_default_config(dest=tmp_path)
        assert result == target
        mock_writer.assert_called_once_with(target)


# ── main() ──────────────────────────────────────────────────────────────────


class TestMain:
    """main() entry point — argument parsing."""

    def test_init_flag(self, mocker) -> None:  # type: ignore[no-untyped-def]
        mocker.patch("sys.argv", ["profiles", "--init"])
        mock_init = mocker.patch("profiles.app.init_default_config")
        main()
        mock_init.assert_called_once()

    def test_headless_flag(self, mocker) -> None:  # type: ignore[no-untyped-def]
        mocker.patch("sys.argv", ["profiles", "--headless"])
        mock_app = mocker.patch("profiles.app.ProFileApp")
        main()
        mock_app.assert_called_once_with(
            config_path=None,
            headless=True,
            server_only=False,
            no_config_propose=False,
            host="127.0.0.1",
        )
        mock_app.return_value.run.assert_called_once_with(file=None)

    def test_config_and_headless(self, mocker) -> None:  # type: ignore[no-untyped-def]
        mocker.patch("sys.argv", ["profiles", "--config", "custom/.profiles", "--headless"])
        mock_app = mocker.patch("profiles.app.ProFileApp")
        main()
        mock_app.assert_called_once()
        args, kwargs = mock_app.call_args
        assert str(kwargs["config_path"]) == "custom/.profiles"
        assert kwargs["headless"] is True

    def test_file_argument(self, mocker) -> None:  # type: ignore[no-untyped-def]
        mocker.patch("sys.argv", ["profiles", "file.mttl"])
        mock_app = mocker.patch("profiles.app.ProFileApp")
        main()
        mock_app.return_value.run.assert_called_once_with(file="file.mttl")

    def test_default_no_args(self, mocker) -> None:  # type: ignore[no-untyped-def]
        mocker.patch("sys.argv", ["profiles"])
        mock_app = mocker.patch("profiles.app.ProFileApp")
        main()
        mock_app.assert_called_once_with(
            config_path=None,
            headless=False,
            server_only=False,
            no_config_propose=False,
            host="127.0.0.1",
        )


# ── __main__.py ─────────────────────────────────────────────────────────────


class TestMainModule:
    """profiles.__main__ calls app.main()."""

    def test_main_module_has_module_level_call(self) -> None:
        """The ``main()`` call in ``__main__.py`` is the last statement."""
        import ast

        source = (Path(profiles.__file__).parent / "__main__.py").read_text(encoding="utf-8")
        tree = ast.parse(source)
        last = tree.body[-1]
        assert isinstance(last, ast.Expr)
        assert isinstance(last.value, ast.Call)
        assert isinstance(last.value.func, ast.Name)
        assert last.value.func.id == "main"
