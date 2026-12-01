"""Domain actions — file launch, config open, log open.

These are the pure-domain equivalents of the GUI event handlers.  Each
function returns a small ``ActionResult`` so the front-end can decide
how to surface failures (messagebox in the GUI, stderr in the CLI).
"""

from __future__ import annotations

import logging
import os
import shutil
import subprocess
import sys
from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from pathlib import Path

from profiles.core.config.io.yaml_io import write_text_atomic
from profiles.core.config.models import AppConfig, WorkflowStep
from profiles.core.config.template import render_starter_template
from profiles.core.environment.matcher import select_most_specific_pattern
from profiles.core.environment.workflow import (
    WorkflowOutcome,
    filter_steps_by_phase,
    run_workflow,
)
from profiles.core.processing.file_classifier import ensure_trailing_separator
from profiles.core.telemetry import events
from profiles.utils.file_utils import (
    launch_file,
    launch_file_with_args,
    open_file_explorer,
    open_with_default_app,
)

# ``CREATE_NO_WINDOW`` only exists on Windows. Build the kwargs dict once
# at import time so platform branches don't have to repeat the check.
_POPEN_NO_WINDOW: dict[str, int] = (
    {"creationflags": subprocess.CREATE_NO_WINDOW} if os.name == "nt" else {}
)


class ActionStatus(Enum):
    """Outcome of a domain action."""

    SUCCESS = "success"
    NOT_FOUND = "not_found"
    FAILED = "failed"


@dataclass(frozen=True)
class ActionResult:
    """Outcome of a domain action with a human-readable message."""

    status: ActionStatus
    message: str
    path: Path | None = None


def open_config_file(
    config_path: Path,
    *,
    logger: logging.Logger | None = None,
) -> ActionResult:
    """Open the configuration file with the OS default association.

    Args:
        config_path: Path to the configuration file.
        logger: Optional logger to record the attempt.

    Returns:
        ``ActionResult`` describing the outcome.
    """
    if not config_path.exists():
        return ActionResult(
            status=ActionStatus.NOT_FOUND,
            message=f"The configuration file does not exist:\n{config_path}",
            path=config_path,
        )

    if logger is not None:
        events.file_open_config(logger, path=str(config_path))

    if open_with_default_app(config_path):
        return ActionResult(
            status=ActionStatus.SUCCESS,
            message="Configuration file opened.",
            path=config_path,
        )

    return ActionResult(
        status=ActionStatus.FAILED,
        message=f"Could not open configuration file:\n{config_path}",
        path=config_path,
    )


def open_log_file(
    log_path: Path,
    *,
    logger: logging.Logger | None = None,
) -> ActionResult:
    """Open the log file with the OS default association.

    If the file is missing, it is created on demand (parent directory
    included).  This mirrors the GUI behavior so the user can always
    inspect the log.

    Args:
        log_path: Path to the log file.
        logger: Optional logger to record the attempt.

    Returns:
        ``ActionResult`` describing the outcome.
    """
    if not log_path.exists():
        try:
            log_path.parent.mkdir(parents=True, exist_ok=True)
            log_path.touch(exist_ok=True)
        except OSError as exc:
            return ActionResult(
                status=ActionStatus.NOT_FOUND,
                message=f"The log file does not exist:\n{log_path} ({exc})",
                path=log_path,
            )

    if logger is not None:
        events.file_open_log(logger, path=str(log_path))

    if open_with_default_app(log_path):
        return ActionResult(
            status=ActionStatus.SUCCESS,
            message="Log file opened.",
            path=log_path,
        )

    return ActionResult(
        status=ActionStatus.FAILED,
        message=f"Could not open log file:\n{log_path}",
        path=log_path,
    )


# Re-export for backward compatibility — callers (and tests) that reference
# ``profiles.core.actions._launch_with_args`` still work.
_launch_with_args = launch_file_with_args


def launch_selected_file(
    directory: str,
    filename: str,
    release: str,
    username: str,
    *,
    args: str = "",
    logger: logging.Logger | None = None,
    config: AppConfig | None = None,
) -> ActionResult:
    """Launch the file at ``directory / filename`` via the OS association.

    Args:
        directory: Root directory (may be missing trailing separator).
        filename: File path relative to *directory*.
        release: ProFiles release string (logged on success).
        username: Operator name (logged on success).
        args: Optional whitespace-separated arguments forwarded to the
            OS-launcher.  Only used when non-empty; falls back to the
            plain ``launch_file`` path otherwise.
        logger: Optional logger to record the attempt.
        config: Optional loaded :class:`AppConfig`; when provided the
            per-extension hook pipeline is executed around the OS launch.
            Hooks run in two passes: ``phase: pre`` steps (the default)
            before the launch and may short-circuit it (ABORT → FAILED,
            SKIP → SUCCESS with the ``instead`` hook having handled the
            file, CONTINUE → proceed to the OS launch as normal);
            ``phase: post`` steps run only after a successful OS launch,
            before any caller-side ``close_after_execute`` handling (the
            window close happens after this function returns). When the
            launch fails — or the pre phase aborted/skipped it — the post
            phase is skipped entirely (debug-logged).

    Returns:
        ``ActionResult`` describing the outcome.
    """
    normalized = ensure_trailing_separator(directory)
    file_path = Path(normalized) / filename

    if not file_path.exists():
        if logger is not None:
            events.file_not_found(logger, path=str(file_path))
        return ActionResult(
            status=ActionStatus.NOT_FOUND,
            message=f"The selected file does not exist:\n{file_path}",
            path=file_path,
        )

    post_steps: list[WorkflowStep] = []
    if config is not None:
        patterns = list(config.launch_hooks.keys())
        selected_pattern = select_most_specific_pattern(patterns, filename)

        if selected_pattern and selected_pattern in config.launch_hooks:
            steps = list(config.launch_hooks[selected_pattern])
            pre_steps = filter_steps_by_phase(steps, "pre")
            post_steps = filter_steps_by_phase(steps, "post")
            failure_context: list[str] = []
            workflow_outcome = run_workflow(
                pre_steps,
                file_path,
                timeout=config.launch_hook_timeout,
                failmode=config.launch_hook_failmode,
                username=username,
                failure_context=failure_context,
                logger=logger,
                phase="pre",
            )

            if workflow_outcome == WorkflowOutcome.ABORT:
                if logger is not None:
                    events.file_launch_failed(
                        logger, path=str(file_path), error="aborted by launch hook"
                    )
                detail = (
                    "\n".join(failure_context) if failure_context else "A launch hook step failed."
                )
                return ActionResult(
                    status=ActionStatus.FAILED,
                    message=f"Launch aborted by a launch hook.\n\nFile: {file_path}\n\n{detail}",
                    path=file_path,
                )
            if workflow_outcome == WorkflowOutcome.SKIP_LAUNCH:
                if logger is not None:
                    events.file_launched(
                        logger,
                        path=str(file_path),
                        version=release,
                        user=username,
                        args=(args or "-") + " (workflow-skipped)",
                    )
                return ActionResult(
                    status=ActionStatus.SUCCESS,
                    message=f"Launched {file_path} (OS launch handled by workflow)",
                    path=file_path,
                )

    launched = _launch_with_args(file_path, args) if args else launch_file(file_path)

    if not launched:
        if logger is not None:
            events.file_launch_failed(logger, path=str(file_path), error="OS launch failed")
            if post_steps:
                events.trace(
                    logger,
                    component="launch",
                    message="OS launch failed — skipping post-launch hook steps",
                )
        return ActionResult(
            status=ActionStatus.FAILED,
            message=(
                f"Failed to open the file:\n{file_path}\n\n"
                "Please check the file path and associations."
            ),
            path=file_path,
        )

    if logger is not None:
        events.file_launched(
            logger,
            path=str(file_path),
            version=release,
            user=username,
            args=args or "-",
        )

    # Post-launch phase: run `phase: post` steps only now that the OS launch
    # has actually succeeded. The outcome is consumed: an ABORT here (a post
    # step failure or a user answering "No") merely ends the post workflow —
    # the launch is already done and must not surface as aborted.
    if post_steps:
        post_outcome = run_workflow(
            post_steps,
            file_path,
            timeout=config.launch_hook_timeout if config is not None else None,
            failmode=config.launch_hook_failmode if config is not None else "warn",
            username=username,
            logger=logger,
            phase="post",
        )
        if logger is not None:
            events.trace(
                logger,
                component="launch",
                message=f"Post-launch workflow ended: {post_outcome.value}",
            )

    return ActionResult(
        status=ActionStatus.SUCCESS,
        message=f"Launched {file_path}",
        path=file_path,
    )


def write_starter_config(
    path: Path,
    *,
    cwd: Path | str | None = None,
    home: Path | str | None = None,
    logger: logging.Logger | None = None,
) -> ActionResult:
    """Write the documented starter ``.profiles`` to *path*.

    The parent directory must already exist. The template embeds
    ``str(Path.cwd())`` (or *cwd* if provided) as the default ``search_dir``
    so the GUI's Directory field always has a usable fallback, and the current
    user's home (or *home*) in the ``{home}`` recipes.

    Args:
        path: Target path for the new ``.profiles`` file.
        cwd: Optional directory for template substitution (default: CWD).
        home: Optional home directory for the recipe paths (default: the
            current user's home, written with forward slashes).
        logger: Optional logger used to record the write.

    Returns:
        ``ActionResult`` describing the outcome.
    """
    target = Path(path)
    search_cwd = str(cwd) if cwd is not None else str(Path.cwd())
    search_home = Path(home).as_posix() if home is not None else Path.home().as_posix()
    body = render_starter_template(cwd=search_cwd, home=search_home)

    try:
        write_text_atomic(target, body)
    except OSError as exc:
        if logger is not None:
            events.config_create_failed(logger, path=str(target), error=str(exc))
        return ActionResult(
            status=ActionStatus.FAILED,
            message=f"Could not write starter configuration:\n{target} ({exc})",
            path=target,
        )

    if logger is not None:
        events.config_created(logger, path=str(target))
    return ActionResult(
        status=ActionStatus.SUCCESS,
        message=f"Starter configuration written:\n{target}",
        path=target,
    )


def _downloads_target(filename: str, *, default_prefix: str, suffix: str) -> Path:
    """Resolve a sanitized target path in the user's Downloads directory.

    The suggested name is reduced to a bare file name (no directories, no
    hidden files) and forced to *suffix*; an unusable name falls back to a
    timestamped one. The target directory is ``~/Downloads`` when it exists,
    otherwise the home directory.
    """
    bare_name = Path(filename).name.strip()
    if not bare_name or bare_name.startswith("."):
        bare_name = f"{default_prefix}-{datetime.now():%Y%m%d-%H%M%S}{suffix}"
    if not bare_name.lower().endswith(suffix):
        bare_name += suffix

    downloads_dir = Path.home() / "Downloads"
    target_dir = downloads_dir if downloads_dir.is_dir() else Path.home()
    return target_dir / bare_name


def save_csv_export(
    content: str,
    filename: str,
    *,
    logger: logging.Logger | None = None,
) -> ActionResult:
    """Write CSV export content to the user's Downloads directory.

    Browser downloads do not work inside the desktop webview, so the
    server persists the file instead.  The suggested name is reduced to
    a bare file name (no directories, no hidden files) and forced to a
    ``.csv`` suffix; an unusable name falls back to a timestamped one.
    The target directory is ``~/Downloads`` when it exists, otherwise
    the home directory.

    Args:
        content: Full CSV text to write.
        filename: Suggested file name; sanitized before use.
        logger: Optional logger used to record the write.

    Returns:
        ``ActionResult`` describing the outcome, with the written path.
    """
    target = _downloads_target(filename, default_prefix="profiles-export", suffix=".csv")

    try:
        target.write_text(content, encoding="utf-8")
    except OSError as exc:
        if logger is not None:
            events.file_exported(
                logger, kind="csv", path=str(target), status="failed", error=str(exc)
            )
        return ActionResult(
            status=ActionStatus.FAILED,
            message=f"Could not write CSV export:\n{target} ({exc})",
            path=target,
        )

    if logger is not None:
        events.file_exported(logger, kind="csv", path=str(target), status="ok")
    return ActionResult(
        status=ActionStatus.SUCCESS,
        message=f"CSV exported to {target}",
        path=target,
    )


def save_image_export(
    data: bytes,
    filename: str,
    *,
    logger: logging.Logger | None = None,
) -> ActionResult:
    """Write binary image data to the user's Downloads directory.

    Browser downloads (``<a download>``) are a no-op inside the desktop
    webview, so the server persists the bytes instead — the same mechanism
    as :func:`save_csv_export`.

    Args:
        data: Raw image bytes to write (e.g. a decoded PNG QR code).
        filename: Suggested file name; sanitized before use.
        logger: Optional logger used to record the write.

    Returns:
        ``ActionResult`` describing the outcome, with the written path.
    """
    target = _downloads_target(filename, default_prefix="profiles-qr", suffix=".png")

    try:
        target.write_bytes(data)
    except OSError as exc:
        if logger is not None:
            events.file_exported(
                logger, kind="image", path=str(target), status="failed", error=str(exc)
            )
        return ActionResult(
            status=ActionStatus.FAILED,
            message=f"Could not write image:\n{target} ({exc})",
            path=target,
        )

    if logger is not None:
        events.file_exported(logger, kind="image", path=str(target), status="ok")
    return ActionResult(
        status=ActionStatus.SUCCESS,
        message=f"Image saved to {target}",
        path=target,
    )


def clear_file(
    file_path: Path,
    *,
    logger: logging.Logger | None = None,
) -> ActionResult:
    """Delete the given file from the filesystem.

    Args:
        file_path: Path to the file to delete.
        logger: Optional logger to record the attempt.

    Returns:
        ``ActionResult`` describing the outcome.
    """
    if not file_path.exists():
        if logger is not None:
            events.file_not_found(logger, path=str(file_path))
        return ActionResult(
            status=ActionStatus.NOT_FOUND,
            message=f"The file does not exist:\n{file_path}",
            path=file_path,
        )

    if not file_path.is_file():
        if logger is not None:
            events.file_not_a_file(logger, path=str(file_path))
        return ActionResult(
            status=ActionStatus.FAILED,
            message=f"Not a file:\n{file_path}",
            path=file_path,
        )

    try:
        file_path.unlink()
    except OSError as exc:
        if logger is not None:
            events.file_delete_failed(logger, path=str(file_path), error=str(exc))
        return ActionResult(
            status=ActionStatus.FAILED,
            message=f"Failed to delete file:\n{file_path}\n\n{exc}",
            path=file_path,
        )

    if logger is not None:
        events.file_deleted(logger, path=str(file_path))
    return ActionResult(
        status=ActionStatus.SUCCESS,
        message=f"File deleted:\n{file_path}",
        path=file_path,
    )


# ---------------------------------------------------------------------------
# File manager & terminal helpers
# ---------------------------------------------------------------------------


def reveal_in_file_manager(
    file_path: Path,
    *,
    logger: logging.Logger | None = None,
) -> ActionResult:
    """Reveal *file_path* in the OS file explorer.

    macOS uses ``open -R`` (select in Finder).
    Windows uses ``explorer /select``.
    Linux falls back to :func:`open_file_explorer` on the parent directory.

    Args:
        file_path: Path of the file to reveal.
        logger: Optional telemetry logger; when given, the outcome is
            recorded as FILE_REVEALED (issue #268 §7).

    Returns:
        ``ActionResult`` describing the outcome.
    """
    if not file_path.exists():
        if logger is not None:
            events.file_revealed(
                logger, path=str(file_path), status="failed", error="file not found"
            )
        return ActionResult(
            status=ActionStatus.NOT_FOUND,
            message=f"The file does not exist:\n{file_path}",
            path=file_path,
        )

    try:
        if sys.platform == "darwin":
            with subprocess.Popen(["open", "-R", str(file_path)]) as proc:
                proc.wait()
        elif os.name == "nt":
            # Pass a command-line *string*, not an argv list:
            # subprocess would quote the whole ``/select,<path>`` token when
            # the path contains spaces, and Explorer parses that as an
            # unrelated folder. Quote the path only.
            with subprocess.Popen(
                f'explorer /select,"{file_path}"',
                **_POPEN_NO_WINDOW,
            ) as proc:
                proc.wait()
        else:
            # Linux: open parent directory
            if not open_file_explorer(file_path.parent):
                if logger is not None:
                    events.file_revealed(
                        logger,
                        path=str(file_path),
                        status="failed",
                        error="file manager open failed",
                    )
                return ActionResult(
                    status=ActionStatus.FAILED,
                    message=f"Could not open file manager for:\n{file_path}",
                    path=file_path,
                )
    except OSError as exc:
        if logger is not None:
            events.file_revealed(logger, path=str(file_path), status="failed", error=str(exc))
        return ActionResult(
            status=ActionStatus.FAILED,
            message=f"Failed to reveal file:\n{exc}",
            path=file_path,
        )

    if logger is not None:
        events.file_revealed(logger, path=str(file_path), status="ok")
    return ActionResult(
        status=ActionStatus.SUCCESS,
        message=f"Revealed in file manager:\n{file_path}",
        path=file_path,
    )


def open_terminal_in_directory(
    path: Path,
    *,
    logger: logging.Logger | None = None,
) -> ActionResult:
    """Open a terminal session in *path* (which must be a directory).

    macOS: ``open -a Terminal <path>``
    Windows: ``cmd /K cd /D <path>``
    Linux: tries ``x-terminal-emulator``, ``gnome-terminal``,
    ``konsole``, ``xfce4-terminal`` in order.

    Args:
        path: Directory to open the terminal in.
        logger: Optional telemetry logger; when given, the outcome is
            recorded as EXTERNAL_OPENED with ``kind="terminal"``
            (issue #268 §7).

    Returns:
        ``ActionResult`` describing the outcome.
    """
    if not path.is_dir():
        if logger is not None:
            events.external_opened(
                logger, kind="terminal", path=str(path), status="failed", error="not a directory"
            )
        return ActionResult(
            status=ActionStatus.NOT_FOUND,
            message=f"Not a directory:\n{path}",
            path=path,
        )

    try:
        if sys.platform == "darwin":
            with subprocess.Popen(["open", "-a", "Terminal", str(path)]):
                pass
        elif os.name == "nt":
            with subprocess.Popen(
                ["cmd", "/c", "start", "cmd", "/K", f"cd /D {path}"],
                **_POPEN_NO_WINDOW,
            ):
                pass
        else:
            # Linux: find first available terminal
            opener: list[str] | None = None
            for cmd in (
                ["x-terminal-emulator", "--working-directory", str(path)],
                ["gnome-terminal", "--working-directory", str(path)],
                ["konsole", "--workdir", str(path)],
                ["xfce4-terminal", "--working-directory", str(path)],
            ):
                if shutil.which(cmd[0]):
                    opener = cmd
                    break
            if opener is None:
                if logger is not None:
                    events.external_opened(
                        logger,
                        kind="terminal",
                        path=str(path),
                        status="failed",
                        error="no terminal emulator found",
                    )
                return ActionResult(
                    status=ActionStatus.FAILED,
                    message=f"No terminal emulator found.\nFolder: {path}",
                    path=path,
                )
            with subprocess.Popen(opener):
                pass
    except OSError as exc:
        if logger is not None:
            events.external_opened(
                logger, kind="terminal", path=str(path), status="failed", error=str(exc)
            )
        return ActionResult(
            status=ActionStatus.FAILED,
            message=f"Failed to open terminal:\n{exc}",
            path=path,
        )

    if logger is not None:
        events.external_opened(logger, kind="terminal", path=str(path), status="ok")
    return ActionResult(
        status=ActionStatus.SUCCESS,
        message=f"Terminal opened in:\n{path}",
        path=path,
    )
