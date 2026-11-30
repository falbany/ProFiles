"""Interactive workflow runner routes for stepping through file launch hooks."""

from __future__ import annotations

import logging
import time
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel

from profiles.core import actions
from profiles.core.config.models import WorkflowStep
from profiles.core.environment import matcher, workflow
from profiles.core.environment.workflow import _substitute_variables
from profiles.utils.network import get_hostname, get_username
from profiles.utils.path_utils import normalize_user_path

router = APIRouter(prefix="/api/workflow", tags=["workflow"])

# Dedicated application logger: workflow execution traces and captured
# command output land in profiles.log and the web log viewer.
_LOGGER = logging.getLogger("profiles")


@dataclass
class StepRecord:
    index: int
    action: str
    command: str
    message: str = ""
    ask: str | None = None
    wait: bool = True
    phase: str = "pre"
    status: Literal["pending", "running", "completed", "skipped", "failed"] = "pending"
    note: str = ""
    output: str = ""


@dataclass
class WorkflowSession:
    session_id: str
    directory: Path
    filename: str
    file_path: Path
    pattern: str
    steps: list[WorkflowStep]
    step_records: list[StepRecord]
    # Index of the OS launch point inside *steps*: pre steps occupy
    # [0, launch_index), post steps [launch_index, len(steps)).
    launch_index: int = 0
    launched: bool = False
    current_index: int = 0
    status: Literal[
        "idle",
        "running",
        "waiting_ask",
        "waiting_notify",
        "waiting_notice",
        "completed",
        "aborted",
        "failed",
    ] = "idle"
    ask_prompt: str | None = None
    ask_message: str | None = None
    ask_answered: bool = False
    notify_message: str | None = None
    notice_message: str | None = None
    notice_acknowledged: bool = False
    final_message: str = ""
    last_output: str = ""
    release: str = ""
    args: str = ""
    created_at: float = field(default_factory=time.time)


# In-memory session store
_sessions: dict[str, WorkflowSession] = {}

# Terminal sessions (completed / aborted / failed) are evicted once older
# than this TTL, so a long-lived desktop process does not accumulate them.
_SESSION_TTL_SECONDS = 3600

_TERMINAL_STATUSES = ("completed", "aborted", "failed")


def _purge_stale_sessions() -> None:
    """Drop terminal sessions past the TTL (interactive ones are kept)."""
    now = time.time()
    stale = [
        session_id
        for session_id, session in _sessions.items()
        if session.status in _TERMINAL_STATUSES and now - session.created_at > _SESSION_TTL_SECONDS
    ]
    for session_id in stale:
        del _sessions[session_id]


class StartWorkflowRequest(BaseModel):
    directory: str = ""
    filename: str = ""
    # Absolute scanned-row path (#262): wins over ``directory``/``filename``
    # (same multi-path rationale as the launch route).
    path: str | None = None
    release: str = ""
    args: str = ""


class RespondWorkflowRequest(BaseModel):
    action: Literal["yes", "skip", "no", "ack", "bypass"]


def _format_step_record(r: StepRecord) -> dict:
    return {
        "index": r.index,
        "action": r.action,
        "command": r.command,
        "message": r.message,
        "ask": r.ask,
        "wait": r.wait,
        "phase": r.phase,
        "status": r.status,
        "note": r.note,
        "output": r.output,
    }


# The engine facade is internal to core; sessions reuse it deliberately.
# pylint: disable=protected-access
def _execute_step_with_capture(
    step: WorkflowStep,
    session: WorkflowSession,
    *,
    username: str,
    hostname: str,
) -> tuple[workflow.WorkflowOutcome | None, str, list[str]]:
    """Execute *step* with logging and capture enabled.

    The dedicated application logger keeps execution traces and captured
    output in profiles.log (web log viewer).

    Returns:
        ``(outcome, captured_output, failure_context)`` where
        *captured_output* is the blocking command's combined streams and
        *failure_context* carries the rc/output failure description of a
        terminal failure (empty otherwise).
    """
    state = workflow._WorkflowState()
    failure_context: list[str] = []
    ret = workflow._execute_step(
        step,
        session.file_path,
        headless=True,
        username=username,
        hostname=hostname,
        show_notice=False,
        logger=_LOGGER,
        state=state,
        failure_context=failure_context,
    )
    return ret, state.last_output, failure_context


def _launch_session_file(session: WorkflowSession) -> bool:
    """Perform the OS launch of the session's file (with args when set)."""
    if session.args:
        return actions.launch_file_with_args(session.file_path, session.args)
    return actions.launch_file(session.file_path)


def _interactive_pause(
    session: WorkflowSession,
    step: WorkflowStep,
    rec: StepRecord,
    *,
    username: str,
    hostname: str,
) -> bool:
    """Pause the session on the step's interactive gate, if any.

    Handles the three pausing branches — ask prompt, command-step notice,
    notify acknowledgement — setting the matching ``waiting_*`` status.
    Returns True when the session paused (the caller must stop advancing).
    """
    # If step has an ask prompt and we haven't asked yet:
    # the dialog composes the step's Markdown message (if any) above
    # the ask question, mirroring the native engine behavior.
    if step.ask and not session.ask_answered:
        command_sub, message_sub = workflow._resolve_step_texts(
            step,
            session.file_path,
            username=username,
            hostname=hostname,
            last_output=session.last_output,
        )
        ask_content = _substitute_variables(
            step.ask,
            session.file_path,
            command=command_sub,
            message=message_sub,
            username=username,
            hostname=hostname,
            output=session.last_output,
        )
        session.status = "waiting_ask"
        session.ask_prompt = ask_content
        session.ask_message = message_sub if step.message else None
        rec.status = "running"
        return True

    # Non-blocking notice for a command step's message (no ask guard):
    # pause until the web UI acknowledges, then execute the command.
    # Placed after the condition check so skipped steps stay silent.
    if (
        step.action != "notify"
        and step.message
        and not step.ask
        and not session.notice_acknowledged
    ):
        _, message_sub = workflow._resolve_step_texts(
            step,
            session.file_path,
            username=username,
            hostname=hostname,
            last_output=session.last_output,
        )
        session.status = "waiting_notice"
        session.notice_message = message_sub
        rec.status = "running"
        return True

    # If step is notify and we haven't acknowledged yet. A notify step
    # whose composed ask dialog was just answered is handled by the caller
    # (single-gate completion, #22) — never pause a second time here.
    if (
        step.action == "notify"
        and session.notify_message is None
        and not (step.ask and session.ask_answered)
    ):
        _, msg_text = workflow._resolve_step_texts(
            step,
            session.file_path,
            username=username,
            hostname=hostname,
            last_output=session.last_output,
        )
        session.status = "waiting_notify"
        session.notify_message = msg_text
        rec.status = "running"
        return True

    return False


def _execute_and_resolve(
    session: WorkflowSession,
    step: WorkflowStep,
    rec: StepRecord,
    index: int,
    *,
    username: str,
    hostname: str,
) -> bool:
    """Execute a non-interactive step and record its outcome.

    Returns True when the session reached a terminal state and the caller
    must stop advancing.
    """
    # Execute action (run, check, replace, run_after)
    ret, captured_output, failure_context = _execute_step_with_capture(
        step, session, username=username, hostname=hostname
    )

    if step.action in ("run", "check", "replace"):
        rec.output = captured_output
        session.last_output = captured_output

    if step.action == "replace":
        # replace returns WorkflowOutcome.SKIP_LAUNCH (not int), or None
        rec.status = "completed"
        session.status = "completed"
        command_sub, _ = workflow._resolve_step_texts(
            step,
            session.file_path,
            username=username,
            hostname=hostname,
            last_output=session.last_output,
        )
        session.final_message = f"Launched replacement: {command_sub or step.command}"
        return True

    if step.action == "run_after":
        # run_after runs asynchronously in background and must not block
        rec.status = "completed"
        return False

    if ret is not None and ret != 0:
        rec.status = "failed"
        on_fail = step.on_failure or "warn"
        if on_fail in ("stop", "abort"):
            session.status = "failed"
            # failure_context carries the rc + captured-output
            # description for steps configured to reveal them.
            session.final_message = (
                failure_context[-1] if failure_context else f"Step {index + 1} failed"
            )
            return True
        rec.note = "Warning: step returned error outcome"
    else:
        rec.status = "completed"

    return False


# pylint: enable=protected-access


def _advance_session(session: WorkflowSession) -> None:
    """Run steps synchronously until reaching an interactive prompt or end."""
    username = get_username()
    hostname = get_hostname()

    while session.current_index < len(session.steps):
        i = session.current_index
        step = session.steps[i]
        rec = session.step_records[i]

        # OS launch point: every pre step has run. Launch the file; the
        # step at *i* is the first post step and proceeds only after a
        # successful launch (#9).
        if i == session.launch_index:
            session.launched = _launch_session_file(session)
            if not session.launched:
                session.status = "failed"
                session.final_message = "Failed to open file"
                return
            # Fall through: process the first post step in this iteration.

        if _interactive_pause(session, step, rec, username=username, hostname=hostname):
            return

        # A notify step's composed ask dialog IS its notification display:
        # once the guard is answered, complete the step instead of pausing
        # a second time in waiting_notify (#22).
        if step.action == "notify" and step.ask and session.ask_answered:
            rec.status = "completed"
            session.ask_prompt = None
            session.ask_message = None
            session.ask_answered = False
            session.current_index += 1
            continue

        # Execute normal or acknowledged step
        rec.status = "running"
        session.ask_prompt = None
        session.ask_message = None
        session.ask_answered = False
        session.notify_message = None
        session.notice_acknowledged = False

        if not workflow.evaluate_step_condition(
            step,
            session.file_path,
            username=username,
            hostname=hostname,
            output=session.last_output,
        ):
            rec.status = "skipped"
            rec.note = "Condition not met"
            session.current_index += 1
            continue

        if step.action == "notify":
            rec.status = "completed"
            session.current_index += 1
            continue

        if _execute_and_resolve(session, step, rec, i, username=username, hostname=hostname):
            return

        session.current_index += 1

    # All steps completed. When there were no post steps the OS launch has
    # not happened yet (the loop ended at the launch point); otherwise it
    # already succeeded mid-loop.
    if not session.launched:
        session.launched = _launch_session_file(session)
        if not session.launched:
            session.status = "failed"
            session.final_message = "Failed to open file"
            return

    session.status = "completed"
    session.final_message = f"Launched {session.file_path.name}"


@router.post("/start")
async def start_workflow(payload: StartWorkflowRequest, request: Request) -> dict:
    state = getattr(request.app.state, "server_state", None)
    config = getattr(state, "config", None) if state else None
    if not config or not config.launch_hooks:
        raise HTTPException(status_code=400, detail="No launch workflows configured")

    if payload.path:
        target_file = normalize_user_path(payload.path)
        roots = state.scan_roots() if state else []
        if roots and not any(target_file.is_relative_to(root) for root in roots):
            raise HTTPException(
                status_code=400,
                detail=f"File is outside the scanned directories: {target_file}",
            )
        target_dir = target_file.parent
        filename = target_file.name
    else:
        target_dir = normalize_user_path(payload.directory)
        target_file = target_dir / payload.filename
        filename = payload.filename
    if not target_file.exists():
        raise HTTPException(status_code=404, detail="File does not exist")

    patterns = list(config.launch_hooks.keys())
    matched_pattern = matcher.select_most_specific_pattern(patterns, filename)
    if not matched_pattern or matched_pattern not in config.launch_hooks:
        raise HTTPException(status_code=400, detail="No matching workflow found for file")

    _purge_stale_sessions()

    steps = list(config.launch_hooks[matched_pattern])
    pre_steps = workflow.filter_steps_by_phase(steps, "pre")
    post_steps = workflow.filter_steps_by_phase(steps, "post")
    # Execution order is pre steps then post steps (each phase keeps its
    # configured order), so the OS launch point always sits between them.
    steps = pre_steps + post_steps
    launch_index = len(pre_steps)
    username = get_username()
    hostname = get_hostname()
    step_records = [
        StepRecord(
            index=idx + 1,
            action=s.action,
            # Display mirrors execution: the engine shell-quotes token
            # values spliced into commands (shell-injection hardening).
            command=_substitute_variables(
                s.command,
                target_file,
                username=username,
                hostname=hostname,
                shell_quote=True,
            ),
            message=_substitute_variables(
                s.message,
                target_file,
                username=username,
                hostname=hostname,
            ),
            ask=_substitute_variables(
                s.ask,
                target_file,
                username=username,
                hostname=hostname,
            )
            if s.ask
            else None,
            wait=s.wait,
            phase=s.phase,
        )
        for idx, s in enumerate(steps)
    ]

    session_id = str(uuid.uuid4())
    session = WorkflowSession(
        session_id=session_id,
        directory=target_dir,
        filename=filename,
        file_path=target_file,
        pattern=matched_pattern,
        steps=steps,
        step_records=step_records,
        launch_index=launch_index,
        release=payload.release,
        args=payload.args,
    )
    _sessions[session_id] = session

    # Advance until first interactive prompt or finish
    _advance_session(session)

    return {
        "session_id": session_id,
        "filename": filename,
        "pattern": matched_pattern,
        "status": session.status,
        "current_index": session.current_index,
        "ask_prompt": session.ask_prompt,
        "ask_message": session.ask_message,
        "notice_message": session.notice_message,
        "notify_message": session.notify_message,
        "final_message": session.final_message,
        "last_output": session.last_output,
        "steps": [_format_step_record(r) for r in session.step_records],
    }


@router.get("/{session_id}")
async def get_workflow_session(session_id: str) -> dict:
    session = _sessions.get(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    return {
        "session_id": session_id,
        "filename": session.filename,
        "pattern": session.pattern,
        "status": session.status,
        "current_index": session.current_index,
        "ask_prompt": session.ask_prompt,
        "ask_message": session.ask_message,
        "notice_message": session.notice_message,
        "notify_message": session.notify_message,
        "final_message": session.final_message,
        "last_output": session.last_output,
        "steps": [_format_step_record(r) for r in session.step_records],
    }


def _skip_step_record(session: WorkflowSession, index: int, note: str) -> None:
    """Mark a step record skipped with *note* (bypass paths)."""
    rec = session.step_records[index]
    rec.status = "skipped"
    rec.note = note


def _drop_active_gate(session: WorkflowSession) -> None:
    """Clear whichever interactive gate the session currently sits on."""
    session.ask_prompt = None
    session.ask_message = None
    session.ask_answered = False
    session.notify_message = None
    session.notice_message = None
    session.notice_acknowledged = False


@router.post("/{session_id}/respond")
async def respond_workflow(session_id: str, payload: RespondWorkflowRequest) -> dict:
    session = _sessions.get(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    if payload.action == "bypass":
        # Web-UI escape hatch: skip everything that is still pending and
        # make sure the file gets launched. Only meaningful while parked on
        # an interactive gate (between requests the session is either on a
        # gate or terminal — commands run synchronously inside advance).
        if session.status not in ("waiting_ask", "waiting_notify", "waiting_notice"):
            raise HTTPException(status_code=400, detail="No active prompt to bypass")
        _skip_step_record(session, session.current_index, "Bypassed by user")
        _drop_active_gate(session)

        if session.current_index < session.launch_index:
            # Pre phase: skip every remaining pre step, then jump to the
            # launch point — _advance_session performs the OS launch there
            # and continues into the post phase, which still applies (#9).
            for i in range(session.current_index + 1, session.launch_index):
                _skip_step_record(session, i, "Bypassed by user")
            session.current_index = session.launch_index
            _advance_session(session)
        else:
            # Post phase: the OS launch already happened (a gate can only
            # pause after the launch point was passed), so bypassing just
            # ends the post workflow.
            for i in range(session.current_index + 1, len(session.steps)):
                _skip_step_record(session, i, "Bypassed by user")
            session.current_index = len(session.steps)
            session.status = "completed"
            session.final_message = f"Launched {session.file_path.name}"

    elif session.status == "waiting_notice":
        if payload.action != "ack":
            raise HTTPException(status_code=400, detail="Expected ack for notice")
        session.notice_message = None
        session.notice_acknowledged = True
        _advance_session(session)

    elif session.status == "waiting_notify":
        if payload.action != "ack":
            raise HTTPException(status_code=400, detail="Expected ack for notification")
        session.notify_message = None
        session.step_records[session.current_index].status = "completed"
        session.current_index += 1
        _advance_session(session)

    elif session.status == "waiting_ask":
        if payload.action == "no":
            if session.current_index >= session.launch_index and session.launched:
                # A "No" on a post step only ends the post-launch workflow:
                # the OS launch already happened (#9), so this must not
                # surface as an abort of the (completed) launch.
                rec = session.step_records[session.current_index]
                rec.status = "skipped"
                rec.note = "Post-launch workflow ended by user"
                session.status = "completed"
                session.final_message = f"Launched {session.file_path.name}"
                return {
                    "session_id": session_id,
                    "status": session.status,
                    "final_message": session.final_message,
                    "steps": [_format_step_record(r) for r in session.step_records],
                }
            session.status = "aborted"
            session.step_records[session.current_index].status = "failed"
            session.step_records[session.current_index].note = "Aborted by user"
            session.final_message = "Workflow aborted by user."
            return {
                "session_id": session_id,
                "status": session.status,
                "final_message": session.final_message,
                "steps": [_format_step_record(r) for r in session.step_records],
            }
        elif payload.action == "skip":
            session.step_records[session.current_index].status = "skipped"
            session.step_records[session.current_index].note = "Skipped by user"
            session.ask_prompt = None
            if session.current_index == session.launch_index - 1:
                # Skipping the last pre step skips the OS launch (and the
                # post phase with it).
                session.status = "completed"
                session.final_message = "Skipped launch on final step."
                return {
                    "session_id": session_id,
                    "status": session.status,
                    "final_message": session.final_message,
                    "steps": [_format_step_record(r) for r in session.step_records],
                }
            session.current_index += 1
            _advance_session(session)
        elif payload.action == "yes":
            session.ask_prompt = None
            session.ask_answered = True
            _advance_session(session)

    return {
        "session_id": session_id,
        "status": session.status,
        "current_index": session.current_index,
        "ask_prompt": session.ask_prompt,
        "ask_message": session.ask_message,
        "notice_message": session.notice_message,
        "notify_message": session.notify_message,
        "final_message": session.final_message,
        "last_output": session.last_output,
        "steps": [_format_step_record(r) for r in session.step_records],
    }


@router.post("/{session_id}/abort")
async def abort_workflow(session_id: str) -> dict:
    """Abort a still-interactive session (modal closed mid-workflow).

    Idempotent: aborting an already-terminal session is a no-op that
    returns its current state; unknown ids 404.
    """
    session = _sessions.get(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    if session.status not in _TERMINAL_STATUSES:
        if session.current_index < len(session.step_records):
            interrupted = session.step_records[session.current_index]
            if interrupted.status == "running":
                interrupted.status = "failed"
                interrupted.note = "Aborted by user (modal closed)"
        session.status = "aborted"
        session.final_message = "Aborted by user (modal closed)."
        session.ask_prompt = None
        session.ask_message = None
        session.notify_message = None
        session.notice_message = None

    return {
        "session_id": session_id,
        "status": session.status,
        "current_index": session.current_index,
        "ask_prompt": session.ask_prompt,
        "ask_message": session.ask_message,
        "notice_message": session.notice_message,
        "notify_message": session.notify_message,
        "final_message": session.final_message,
        "last_output": session.last_output,
        "steps": [_format_step_record(r) for r in session.step_records],
    }
