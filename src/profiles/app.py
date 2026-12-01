"""ProFiles application entry point.

Supports interactive mode (web UI in a desktop shell or browser) and
headless CLI mode (automated). In headless mode, files can be launched
via command-line arguments.
"""

from __future__ import annotations

import argparse
import ipaddress
import logging
import os
import platform
import sys
import time
from pathlib import Path

from profiles.core import AppConfig, actions, load_config
from profiles.core.config.io.yaml_io import PRIMARY_CONFIG_NAME
from profiles.core.environment.system import format_user_host
from profiles.core.paths import default_config_path
from profiles.core.processing.scanner import effective_search_boundary, scan_and_process
from profiles.core.telemetry import events
from profiles.core.telemetry.diagnostics import (
    configure_logger,
    default_log_path,
    install_crash_hook,
)
from profiles.launch import (
    detect_launch_context,
    resolve_config_path,
    with_documents,
    with_explicit_config,
)
from profiles.utils.file_utils import DEFAULT_MAX_SEARCH_DEPTH
from profiles.utils.network import get_hostname, get_username

_DEFAULT_PORT = 8088


def host_error(value: str) -> str | None:
    """Validate a ``--host`` bind value; return an error message or ``None``.

    The server socket is IPv4 (see ``profiles.desktop.lifecycle``), so only
    ``0.0.0.0``, ``127.0.0.1`` and plain IPv4 addresses are accepted —
    hostnames and IPv6 literals cannot be used as bind targets.

    Args:
        value: The bind address given on the command line.

    Returns:
        ``None`` when the value can be bound, else a human-readable message.
    """
    message = f"unsupported host '{value}' — use 0.0.0.0, 127.0.0.1, or an IPv4 address"
    try:
        ip = ipaddress.ip_address(value)
    except ValueError:
        return message
    if ip.version != 4:
        return message
    return None


def _stop_port_owner_command(port: int) -> str:
    """Build the OS-appropriate command to free a busy local *port*.

    Embedded in startup errors so the fix is copy-pasteable instead of
    something the user has to go and look up.

    Args:
        port: TCP port number to release.

    Returns:
        A single-line shell command killing whatever listens on *port*.
    """
    if sys.platform == "win32":
        return (
            f'for /f "tokens=5" %a in '
            f"('netstat -ano ^| findstr :{port} ^| findstr LISTENING') "
            "do taskkill /PID %a /F"
        )
    return f"kill $(lsof -ti:{port} -sTCP:LISTEN)"


class ProFileApp:
    """ProFiles application orchestrator.

    Supports two modes:
    - Interactive mode: web UI in a PyWebView desktop shell (or browser-only
      with ``--server-only``)
    - Headless mode: CLI-only for automated file launching

    Usage::
        # Interactive mode (web GUI)
        app = ProFileApp()
        app.run()

        # Headless mode
        app = ProFileApp(headless=True)
        app.run_headless(file_path="path/to/file.mttl")
    """

    def __init__(
        self,
        config_path: str | Path | None = None,
        log_path: str | Path | None = None,
        headless: bool = False,
        server_only: bool = False,
        no_config_propose: bool = False,
        host: str = "127.0.0.1",
    ) -> None:
        """Initialize the application.

        Args:
            config_path: Path to the .profiles configuration file.
                If None, the config loader searches the folder tree.
            log_path: Path to the log file.
            headless: Run without GUI (CLI mode).
            server_only: Run only the web server without opening desktop window.
            no_config_propose: Do not offer to create a .profiles at startup.
            host: Bind address for the web server ('0.0.0.0' serves the LAN).
        """
        self._config_path = Path(config_path) if config_path is not None else None
        self._log_path = Path(log_path) if log_path is not None else default_log_path()
        self._headless = headless
        self._server_only = server_only
        self._no_config_propose = no_config_propose
        self._host = host
        self._config: AppConfig | None = None
        self._logger: logging.Logger | None = None
        # Launch signal that produced ``_config_path`` ("document",
        # "explicit", "cwd", "launcher" — see profiles.launch.context).
        # Defaults to "explicit": a constructor-injected path is handed
        # over deliberately, so it may be forwarded over a handoff.
        # Updated by _resolve_startup_config once the real context is
        # known — a folder-search-resolved launch ("cwd"/"launcher") is
        # then never forwarded over a handoff (issue #188).
        self._launch_source = "explicit"
        # Monotonic timestamp taken alongside the APP_STARTED emission in
        # run() (issue #268 §5) — the uptime anchor for APP_CLOSED.
        self._started_at: float | None = None
        # APP_CLOSED exactly-once guard (issue #268 §7): several exit
        # tails may run for one process (a finally block interleaves
        # with sys.exit on the headless path).
        self._app_closed_emitted = False

    @staticmethod
    def _parse_log_level(verbose: str) -> int:
        """Convert verbose string to logging level.

        Args:
            verbose: Verbose level string (DEBUG, INFO, WARNING, ERROR, CRITICAL).

        Returns:
            Corresponding logging level constant.
        """
        try:
            return getattr(logging, verbose.upper(), logging.INFO)
        except (AttributeError, ValueError):
            return logging.INFO

    def _setup_logging(self, level: int | str = logging.INFO) -> logging.Logger:
        """Configure the logging subsystem.

        Configures a rotating file logger with the ``user@host`` source
        identifier and routes uncaught exceptions into the log.

        Args:
            level: Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL).

        Returns:
            Configured logger instance.
        """
        logger = configure_logger(
            log_path=self._log_path,
            source=format_user_host(get_username(), get_hostname()),
            level=level,
        )
        install_crash_hook(logger)
        return logger

    def _resolve_startup_config(
        self,
        explicit: Path | None,
    ) -> tuple[Path | None, bool, Path]:
        """Return (config_path, config_is_missing, launch_default).

        Uses the launch resolution logic to determine which config file
        should be used for this launch. On macOS a double-clicked
        document is delivered as an ``odoc`` AppleEvent rather than an
        argv entry, so it is captured first and merged into the launch
        context (issue #188). The context source is remembered for the
        busy-port handoff decision.

        The third element is the launch-default target from
        :func:`profiles.core.paths.default_config_path` — where a
        missing configuration would be proposed (``~/.profiles/.profiles``
        for launcher-style launches, the project folder for terminal
        launches; issue #191). The defaults AppConfig carries it when
        nothing was resolved, so the server and UI pre-fill the right
        path without any server-specific override.

        Args:
            explicit: Value of --config flag, if any.

        Returns:
            Tuple of (resolved config path or None, whether it's missing,
            default proposal target).
        """
        documents: tuple[Path, ...] = ()
        if not self._headless:
            from profiles.desktop.appkit_events import capture_open_documents

            documents = capture_open_documents()
        ctx = with_documents(detect_launch_context(), documents)
        ctx = with_explicit_config(ctx, explicit)
        self._launch_source = ctx.source
        resolved = resolve_config_path(ctx)
        is_missing = resolved is not None and not resolved.exists()
        launch_default = default_config_path(ctx.working_directory)
        return resolved, is_missing, launch_default

    def _load_configuration(self, logger: logging.Logger) -> AppConfig:
        """Load the application configuration.

        Uses launch-time resolution to determine which config file to use.
        When nothing resolves, the defaults are bound to the launch-default
        target (``~/.profiles/.profiles`` for launcher starts, issue #191).
        If no config is found and not in server-only mode, offers to create
        a starter configuration.

        Args:
            logger: Logger instance to use for logging.

        Returns:
            The loaded AppConfig (may contain defaults).

        Exits:
            SystemExit(1) if configuration is invalid.
        """
        # Use launch resolution instead of bare self._config_path
        resolved, is_missing, launch_default = self._resolve_startup_config(self._config_path)

        if is_missing:
            events.config_invalid(
                logger,
                path=str(resolved) if resolved is not None else str(launch_default),
                error="Config file not found",
            )
            print(f"ERROR: Configuration file not found: {resolved}", file=sys.stderr)
            sys.exit(1)

        effective_path = resolved if resolved is not None else launch_default
        try:
            config = load_config(effective_path)
            events.config_loaded(
                logger,
                path=str(resolved) if resolved else "auto",
                mode="launch resolution" if resolved else "auto",
                release=config.release,
            )
            self._config_path = effective_path  # Update for later use
            return config
        except (OSError, ValueError) as exc:
            events.config_invalid(logger, path=str(effective_path), error=str(exc))
            print(f"ERROR: Invalid configuration: {exc}", file=sys.stderr)
            sys.exit(1)

    def run(self, file: str | Path | None = None) -> None:
        """Run the ProFiles application.

        The full lifecycle:
        1. Load configuration (to get verbose level)
        2. Configure logging with the specified verbosity
        3. Branch to headless mode, server-only mode, or the web GUI

        Args:
            file: File to launch (headless mode only).
        """
        # Step 1: Load configuration with temporary logger
        temp_logger = self._setup_logging()
        self._config = self._load_configuration(temp_logger)

        # Step 2: Determine logging level
        # If scan_metrics is enabled, force DEBUG level to capture metrics
        if self._config.scan_metrics:
            log_level = logging.DEBUG
        else:
            log_level = self._parse_log_level(self._config.verbose)

        # Step 3: Reconfigure logging with the determined level
        self._logger = self._setup_logging(log_level)

        # Step 3b: APP_STARTED from the common path — exactly once per
        # process, in every mode (GUI, server-only, headless; issue #268
        # §5). pid disambiguates interleaved instances after a desktop
        # handoff; the monotonic timestamp anchors APP_CLOSED uptime.
        _config = self._config
        assert _config is not None  # loaded in Step 1
        self._started_at = time.monotonic()
        events.app_started(
            self._logger,
            pid=os.getpid(),
            version=_config.release,
            headless=self._headless,
            python_version=platform.python_version(),
            os_name=f"{platform.system()} {platform.release()}",
        )

        # Step 4: Branch to headless mode if requested
        if self._headless:
            try:
                sys.exit(self.run_headless(file_path=file))
            finally:
                # APP_CLOSED must reach the live handlers BEFORE they are
                # flushed and closed below (issue #268 §7).
                self._emit_app_closed()
                # Ensure all log handlers are flushed before exit
                for handler in self._logger.handlers[:]:
                    handler.flush()
                    handler.close()
                    self._logger.removeHandler(handler)

        if getattr(self, "_server_only", False):
            self._run_server_only()
            return

        # Step 4 (continued): Launch the web GUI in the desktop shell.
        # (Missing-config proposal lives in the web frontend's config modal
        # and the /api/config/create endpoint.)
        self._run_web_gui()

    def _emit_app_closed(self) -> None:
        """Emit APP_CLOSED exactly once per process, at the first exit call.

        Uptime is measured from the APP_STARTED anchor captured on the
        common ``run()`` path (issue #268 §5). A process that exits
        before APP_STARTED fired — a configuration failure, for
        instance — logs nothing: an uptime without a start event would
        be meaningless. The flag guards the exactly-once contract
        (issue #268 §7) because ``finally`` blocks can interleave with
        ``sys.exit``.
        """
        if self._app_closed_emitted or self._started_at is None or self._logger is None:
            return
        self._app_closed_emitted = True
        events.app_closed(self._logger, uptime_s=time.monotonic() - self._started_at)

    def _run_server_only(self, port: int = _DEFAULT_PORT, host: str | None = None) -> None:
        """Run only the FastAPI background server without opening PyWebView.

        A busy port is never fatal: the config is handed off to a running
        ProFiles instance when one owns the port, otherwise the server
        retries on the next free port. Nothing is killed automatically.

        Args:
            port: TCP port to serve on.
            host: Bind address; defaults to the ``--host`` CLI value.
        """
        from profiles.desktop.lifecycle import (
            BackgroundServer,
            ServerStartError,
            find_available_port,
        )
        from profiles.utils.network import get_local_ip

        assert self._config is not None
        server = BackgroundServer(config=self._config, host=host or self._host, port=port)
        try:
            server.start()
        except ServerStartError:
            if self._handoff_to_running_instance(port):
                self._emit_app_closed()
                return
            fallback_port = find_available_port(port)
            if fallback_port != port:
                self._announce_fallback_port(port, fallback_port)
            server = BackgroundServer(
                config=self._config, host=host or self._host, port=fallback_port
            )
            try:
                server.start()
            except ServerStartError as exc:
                # Emit before the fatal report so the exit still logs an
                # uptime (issue #268 §7: every server-only exit path).
                self._emit_app_closed()
                self._report_server_start_failure(fallback_port, exc)

        # Advertise LAN URLs only when the bind actually exposes them.
        if (host or self._host) == "0.0.0.0":
            local_ip = get_local_ip()
            print("ProFiles server running at:")
            print(f"  Local:  http://127.0.0.1:{server.port}")
            print(f"  Network: http://{local_ip}:{server.port}")
            print("  Access from other PCs on your network (press Ctrl+C to stop)")
        else:
            print("ProFiles server running at:")
            print(f"  Local:  http://{server.host}:{server.port}")
        try:
            while server.is_running:
                time.sleep(0.5)
        except KeyboardInterrupt:
            print("\nShutting down ProFiles server...")
        finally:
            server.stop()
            self._emit_app_closed()

    def _run_web_gui(self, port: int = _DEFAULT_PORT, host: str | None = None) -> None:
        """Launch web backend via PyWebView desktop shell.

        A busy port is never fatal (issue #4): when a running ProFiles
        instance owns the port the config is forwarded to it and this
        launch exits 0; otherwise the server retries on the next free
        port. The manual "free the port" hint only appears when even the
        fallback port cannot be bound — nothing is killed automatically.

        Args:
            port: TCP port to serve on.
            host: Bind address; defaults to the ``--host`` CLI value.
        """
        from profiles.desktop.launcher import launch_desktop_window
        from profiles.desktop.lifecycle import ServerStartError

        assert self._config is not None
        effective_host = host or self._host
        try:
            launch_desktop_window(self._config, port=port, host=effective_host)
            self._emit_app_closed()
            return
        except ServerStartError:
            pass  # busy port — try handoff or a free port below

        if self._handoff_to_running_instance(port):
            self._emit_app_closed()
            return

        from profiles.desktop.lifecycle import find_available_port

        fallback_port = find_available_port(port)
        if fallback_port != port:
            self._announce_fallback_port(port, fallback_port)
        try:
            launch_desktop_window(self._config, port=fallback_port, host=effective_host)
        except ServerStartError as exc:
            # Emit before the fatal report so the exit still logs an
            # uptime (issue #268 §7: every GUI exit path).
            self._emit_app_closed()
            self._report_server_start_failure(fallback_port, exc)
        else:
            # The fallback window ran and closed — a normal GUI exit.
            self._emit_app_closed()

    def _handoff_to_running_instance(self, port: int) -> bool:
        """Forward the resolved config to a ProFiles instance on *port*.

        The port owner is identified through the instance manifest and a
        secret-token handshake, so foreign processes are never trusted
        (and never touched). Returns True when the running instance
        applied the configuration — the caller should then exit 0.

        Exits:
            Never raises; a failed forward is reported and returns False
            so the caller falls back to a free port.
        """
        from profiles.desktop.handoff import forward_config_to_running_instance

        config_path = self._config_path
        if config_path is None:
            return False
        if self._launch_source not in ("document", "explicit"):
            # Issue #188 defense-in-depth: a config resolved by folder
            # search ("cwd"/"launcher" source) is not necessarily the
            # file the user meant to open — forwarding it would silently
            # swap the running instance's configuration. Fall back to a
            # separate instance on a free port instead.
            return False
        result = forward_config_to_running_instance(port, config_path)
        if result.status == "handed_off":
            print(
                f"Configuration '{Path(config_path).name}' was applied to the "
                f"ProFiles instance already running on port {port}."
            )
            return True
        if result.status == "handoff_failed" and result.detail:
            print(
                f"Config handoff failed ({result.detail}) — starting a separate instance instead.",
                file=sys.stderr,
            )
        return False

    @staticmethod
    def _announce_fallback_port(busy_port: int, fallback_port: int) -> None:
        """Tell the user which free port the new instance will use."""
        print(f"Port {busy_port} is busy — starting ProFiles on free port {fallback_port} instead.")

    def _report_server_start_failure(self, port: int, exc: Exception) -> None:
        """Report an unresolvable server start failure, then exit 1.

        The kill hint is documentation for manual intervention only;
        no code path ever stops the port owner automatically.
        """
        print(f"ERROR: {exc}", file=sys.stderr)
        print(
            "Another process is already using this port. Stop it with:\n"
            f"    {_stop_port_owner_command(port)}",
            file=sys.stderr,
        )
        raise SystemExit(1) from exc

    def run_headless(self, file_path: str | Path | None = None) -> int:
        """Run in headless/CLI mode for automated file launching.

        APP_STARTED is not emitted here: run() emits it once per process
        on the common path (issue #268 §5).

        Args:
            file_path: Path to file to launch. If None, scans directories
                from config and launches files matching criteria.

        Returns:
            Exit code (0 for success, 1 for error).
        """
        # Narrow types for type checker (set in run() before calling this)
        _logger = self._logger
        _config = self._config
        assert _logger is not None
        assert _config is not None

        if not file_path:
            events.scan_complete(
                _logger,
                directory="<headless-all>",
                extension="*",
                filter_text="",
                files=0,
                depth=DEFAULT_MAX_SEARCH_DEPTH,
                duration_ms=None,
            )

        # If file_path is not provided, scan all configured directories
        if not file_path:
            for cfg in _config.configurations:
                ext = _config.extensions[0] if _config.extensions else "All"
                for directory in cfg.scan:
                    # Recursion derives from the effective depth (#253):
                    # depth > 1 scans that many levels below the directory,
                    # depth <= 1 is a flat scan of the directory itself.
                    eff_depth, _ = effective_search_boundary(directory, _config, recursive=True)
                    # Use scan_and_process to enable metrics logging
                    scanned_files = scan_and_process(
                        directory,
                        extension=ext,
                        recursive=eff_depth > 1,
                        exclude_dirs=_config.search_exclude_dirs,
                        exclude_files=cfg.search_exclude_files,
                        config=_config,  # Pass config for scan_metrics
                    )
                    for scanned in scanned_files:
                        result = actions.launch_selected_file(
                            directory=str(scanned.path.parent),
                            filename=scanned.path.name,
                            release=_config.release,
                            username=get_username(),
                            logger=_logger,
                            config=_config,
                        )
                        if result.status is not actions.ActionStatus.SUCCESS:
                            events.file_launch_failed(
                                _logger,
                                path=str(scanned.path),
                                error=result.message,
                            )
            return 0

        # Launch the specified file
        file_path = Path(file_path)
        if not file_path.exists():
            events.file_not_found(logger=_logger, path=str(file_path))
            print(f"ERROR: File not found: {file_path}", file=sys.stderr)
            return 1

        result = actions.launch_selected_file(
            directory=str(file_path.parent),
            filename=file_path.name,
            release=_config.release,
            username=get_username(),
            logger=_logger,
            config=_config,
        )
        if result.status is actions.ActionStatus.SUCCESS:
            return 0

        print(f"ERROR: {result.message}", file=sys.stderr)
        return 1


def init_default_config(dest: Path | None = None) -> Path:
    """Generate a default ``.profiles`` file in the given directory.

    Writes the canonical YAML starter template from
    :mod:`profiles.core.config.template` to *dest* (or the current
    working directory by default). If the file already exists, prints
    a warning and exits.

    Args:
        dest: Destination directory (default: current working directory).

    Returns:
        Path to the generated file.

    Raises:
        SystemExit: If the file already exists or cannot be written.
    """
    if dest is None:
        dest = Path.cwd()
    target = Path(dest) / PRIMARY_CONFIG_NAME

    if target.exists():
        print(
            f"Warning: {target} already exists. Delete it first or use a different directory.",
            file=sys.stderr,
        )
        sys.exit(1)

    from profiles.core.actions import ActionStatus, write_starter_config

    result = write_starter_config(target)
    if result.status is not ActionStatus.SUCCESS:
        print(f"Error: Could not write configuration file: {result.message}", file=sys.stderr)
        sys.exit(1)

    print(f"Default configuration created: {target}")
    return target


def main() -> None:
    """Entry point for the ProFiles application.

    This function is registered as console_scripts entry point
    in pyproject.toml.

    Usage:
        profiles                          Launch the web GUI (default)
        profiles --config path/.profiles  Launch with explicit config
        profiles --headless               Headless: scan & launch all
        profiles --headless file.mttl     Launch specific file
        profiles --init                   Generate default .profiles in CWD
    """
    parser = argparse.ArgumentParser(
        description="ProFiles - Python MuTool Project Launcher",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  profiles                                  Launch the web GUI (default)
  profiles --config /path/to/.profiles      Use explicit config file
  profiles --headless                       Headless: scan & launch all
  profiles --headless file.mttl             Headless: launch specific file
  profiles --init                           Generate default .profiles in CWD
  profiles --host 0.0.0.0                   Serve the local network (also: LAN toggle in the status bar)
        """,
    )
    parser.add_argument(
        "--host",
        default="127.0.0.1",
        type=str,
        help=(
            "Bind address for the web server (default: 127.0.0.1, this "
            "machine only; 0.0.0.0 serves the local network — also "
            "toggleable at runtime from the status bar)"
        ),
    )
    parser.add_argument(
        "--config",
        default=None,
        type=str,
        help="Path to .profiles configuration file (default: auto-search folder tree)",
    )
    parser.add_argument(
        "--init",
        action="store_true",
        help="Generate a default .profiles configuration file in the current directory",
    )
    parser.add_argument(
        "--headless",
        action="store_true",
        help="Run in headless mode (no GUI)",
    )
    parser.add_argument(
        "--server-only",
        action="store_true",
        help="Run local FastAPI server only (no desktop window, for browser/PWA use)",
    )
    parser.add_argument(
        "--no-config-propose",
        action="store_true",
        help="Do not offer to create a .profiles file at startup",
    )
    parser.add_argument(
        "file",
        nargs="?",
        default=None,
        help="File to launch (optional, headless mode only)",
    )

    args = parser.parse_args()

    host_error_message = host_error(args.host)
    if host_error_message is not None:
        parser.error(host_error_message)

    if args.init:
        init_default_config()
        return

    app = ProFileApp(
        config_path=args.config,
        headless=args.headless,
        server_only=args.server_only,
        no_config_propose=args.no_config_propose,
        host=args.host,
    )
    app.run(file=args.file)


if __name__ == "__main__":
    main()
