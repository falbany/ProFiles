"""Config endpoints.

Error contract:
- Missing configuration files answer 404 on ``/load``, ``/content`` and
  ``/reload`` (no path-specific 400/200 variants).
- ``/save`` and ``/save-as`` answer 400 with a ``ValidationIssue[]`` list in
  ``detail`` when validation fails without ``force``; ``/validate`` returns
  the same list in a 200 body.
- Read failures answer 422 (non-UTF-8 file) or 500 with a string ``detail``;
  write failures answer 500 with a string ``detail`` instead of leaking a raw
  traceback.
"""

from __future__ import annotations

import logging
from pathlib import Path

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel

from profiles.core.config.diagnostics import collect_config_issues
from profiles.core.config.io.yaml_io import content_hash, is_config_file_name, write_text_atomic
from profiles.core.config.models import AppConfig
from profiles.core.config.reader import ConfigReader
from profiles.core.config.service import resolve_selection
from profiles.core.config.template import render_starter_template
from profiles.core.paths import default_search_directory
from profiles.core.processing import scanner
from profiles.core.telemetry import events
from profiles.launch.creation import propose_creation
from profiles.server.state import ServerState
from profiles.utils.path_utils import normalize_user_path

# Telemetry logger — same module-level lookup as routes/scan.py: the
# "profiles" logger writes profiles.log (issue #268 §7 route-level events).
_LOGGER = logging.getLogger("profiles")

router = APIRouter(prefix="/api/config", tags=["config"])


class SelectDirectoryRequest(BaseModel):
    directory: str


class LoadConfigRequest(BaseModel):
    config_path: str


class LoadContentRequest(BaseModel):
    filename: str
    content: str


class CreateConfigRequest(BaseModel):
    directory: str


class ValidateRequest(BaseModel):
    content: str
    filename: str


class SaveRequest(BaseModel):
    content: str
    force: bool = False
    # Staleness guard (issue #116): the content hash the editor loaded
    # (from GET /content or a previous save response). Optional — a save
    # without it keeps the legacy no-check behaviour.
    baseline_hash: str | None = None
    # When True a baseline mismatch no longer refuses the write: the user
    # answered the 409 conflict with "overwrite anyway".
    overwrite_changes: bool = False


class SaveAsRequest(BaseModel):
    content: str
    filename: str
    directory: str
    force: bool = False
    overwrite: bool = False


def _is_config_path(path: Path) -> bool:
    """True when *path*'s name matches the documented config whitelist.

    Case-insensitive on purpose: the save-as endpoint accepts
    ``BACKUP.PROFILES`` (its whitelist checks ``filename.lower()``), so the
    apply step that re-reads what was just written must accept it too — a
    case-sensitive comparison here turned a successful save-as into a 400
    with the file already on disk (branch review, issue #95 wave). The
    predicate lives in the core so the desktop odoc applier's skip guard
    (issue #193) stays in lockstep with what this apply step accepts.
    """
    return is_config_file_name(path.name)


def _is_safe_filename(filename: str) -> bool:
    """Return True when *filename* is a bare name that cannot escape its directory.

    Hygiene guard for write endpoints: rejects empty names, ``.``/``..``
    dot segments, and path separators (``/``, ``\\``) so joining the
    filename onto a user directory can never traverse (cf. the
    path-traversal fix in issue #28).
    """
    if not filename or filename in {".", ".."}:
        return False
    return "/" not in filename and "\\" not in filename


def _config_response(state: ServerState) -> dict:
    cfg: AppConfig = state.config
    config_path = state.active_config_path()

    state.config_path = config_path
    cfg.config_path = config_path

    from profiles.core.config import service as config_service
    from profiles.utils.network import get_hostname

    available_dirs = config_service.get_unique_directories(cfg)
    if not state.active_directory and state.active_config_name is None:
        hostname = get_hostname()
        selected = config_service.auto_select_directory(cfg, hostname)
        # Shared commit policy (#255): the startup selection resolves to the
        # (group name, primary root) pair — the same pair the desktop
        # launcher mirror (lifecycle.py) and the scan route commit.
        group_name, primary = config_service.resolve_commit_pair(cfg, selected)
        if group_name is not None:
            # Multi-folder group startup (#255): the committed selection is
            # the config NAME — the picker echoes the 📁 group entry — while
            # filesystem consumers work on the group's primary (first
            # existing) scan root through ``primary_active_directory()``.
            state.active_config_name = group_name
        if primary is not None:
            # Group primary or single-folder/plain path commit, as before.
            state.active_directory = primary
        if not state.active_directory:
            # Fall-through chain, exactly as before: first configured
            # directory, then the policy default. The group echo is
            # cleared — a group with no existing root never became the
            # active selection.
            state.active_config_name = None
            if available_dirs:
                state.active_directory = Path(available_dirs[0])
            else:
                # Empty-config fallback (issue #191): a launcher-style start
                # must pre-fill the picker with the home folder, never
                # System32 or the interpreter directory the CWD happens to be.
                state.active_directory = default_search_directory()

    if not available_dirs:
        available_dirs = [str(state.active_directory)]

    extensions, filters = config_service.merge_config_overrides(cfg, str(state.active_directory))

    # Find the active config matching the selected directory to get its row_colors
    active_config = config_service.find_active_config(cfg, str(state.active_directory))
    row_colors_to_return = active_config.row_colors if active_config is not None else cfg.row_colors

    # Resolved scan boundary depth (#240): the same merge a scan of the
    # active directory would apply (per-station entry → defaults).
    eff_depth, _ = scanner.effective_search_boundary(
        str(state.active_directory), cfg, recursive=True
    )

    return {
        "title": cfg.title,
        "release": cfg.release,
        "search_dir": cfg.search_dir,
        "max_search_depth": eff_depth,
        "theme": cfg.theme,
        "directories": available_dirs,
        # Structured combobox payload (#255): 📁 group entries for
        # multi-folder configs, 📄 path entries otherwise. Additive —
        # ``directories`` keeps its flat path-list shape for existing
        # consumers.
        "directory_entries": [
            {"label": entry.label, "icon": entry.icon, "paths": list(entry.paths)}
            for entry in config_service.get_directory_combobox_values(cfg)
        ],
        "extensions": extensions,
        "filters": filters,
        "search_exclude_dirs": list(cfg.search_exclude_dirs),
        "search_exclude_files": list(cfg.search_exclude_files),
        # Echo of the committed selection (#255): the config NAME while a
        # group is active, else the plain path string.
        "active_directory": state.active_config_name
        or (str(state.active_directory) if state.active_directory else ""),
        # Filesystem anchor for the selection: the group's primary scan
        # root while a group is active, else the active directory itself.
        "active_directory_path": str(state.primary_active_directory() or ""),
        "config_path": str(config_path),
        "config_exists": config_path.exists(),
        "column_headers": list(cfg.column_headers or cfg.column_names),
        "column_names": list(cfg.column_names),
        "row_colors": [[rule[0], rule[1]] for rule in row_colors_to_return],
    }


def _choose_active_directory(cfg: AppConfig, config_path: Path | None) -> Path:
    """Re-derive the active directory exactly like a launch with *cfg*.

    Uses the shared launch-time selection (``search_dir`` → hostname-matched
    machine config → first existing scan dir). ``config_path.parent`` — the
    folder containing the ``.profiles`` file — is only a last resort for
    configs whose scan dirs exist nowhere, ahead of ``Path.cwd()``. For
    dropped (path-less) configs, pass ``config_path=None``.
    """
    from profiles.core.config import service as config_service
    from profiles.utils.network import get_hostname

    selected = config_service.choose_active_directory(cfg, get_hostname())
    if selected is not None:
        return selected
    if config_path is not None and config_path.parent.exists() and config_path.parent.is_dir():
        return config_path.parent
    return Path.cwd()


def apply_config_from_disk(state: ServerState, config_path: Path) -> dict:
    """Validate, load, and apply a config file from disk; return the response.

    Shared by the in-app load endpoint and the cross-instance handoff
    (issue #4) so both apply a launch-equivalent state: config swap,
    ``config_path`` recorded, and the active directory re-derived exactly
    like a launch with this file.

    Raises:
        HTTPException: 404 when the path is missing, 400 when it is not a
            config file.
    """
    if not config_path.exists():
        raise HTTPException(
            status_code=404,
            detail=f"Configuration file not found: {config_path}",
        )
    if not _is_config_path(config_path):
        raise HTTPException(
            status_code=400,
            detail=f"Not a ProFiles configuration file: {config_path}",
        )

    loaded = ConfigReader(config_path).load()
    state.config = loaded
    state.session_trial = False
    state.trial_content = None
    state.config_path = config_path
    state.active_directory = _choose_active_directory(loaded, config_path)
    # The re-derived selection is a plain path, never a group (#255).
    state.active_config_name = None
    return _config_response(state)


def validate_issues(content: str) -> list[dict[str, str]]:
    """Validate configuration *content* in memory without touching live state.

    Delegates to :func:`collect_config_issues`, which reports EVERY
    problem in the draft — unknown keys, bad ``extends`` references,
    cycles, schema violations — so the editor's Problems panel can list
    them all. Only the first YAML *syntax* error is reported (the parser
    stops there); until it is fixed there is no tree to validate further.

    Args:
        content: Raw YAML configuration content.

    Returns:
        ``[]`` when the content parses and validates, otherwise
        ``{"severity": "error" | "warning", "message": ...}`` dicts, one
        per problem (unknown keys surface as ``"error"``).
    """
    return collect_config_issues(content)


def _read_config_text(config_path: Path) -> str:
    """Read a configuration file as UTF-8, mapping failures to HTTP errors."""
    try:
        return config_path.read_text(encoding="utf-8")
    except UnicodeDecodeError as exc:
        raise HTTPException(
            status_code=422,
            detail=f"Configuration file is not valid UTF-8: {config_path}",
        ) from exc
    except OSError as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Cannot read configuration file: {exc}",
        ) from exc


def _write_config_text(config_path: Path, content: str) -> None:
    """Write a configuration file atomically, mapping failures to HTTP errors."""
    try:
        write_text_atomic(config_path, content)
    except OSError as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Cannot write configuration file: {exc}",
        ) from exc


def has_disk_path(state: ServerState) -> bool:
    """Return True when the active configuration is backed by a recorded file.

    The explicit :attr:`ServerState.session_trial` flag takes precedence
    over path presence: a configuration applied from dropped content
    (``POST /load-content``) is a session trial with no disk anchor, even
    though the shared ``_config_response`` helper re-records a resolved
    path into the state for every response (existing shared behavior).
    Save endpoints gate on this helper to refuse writing to a merely
    CWD-resolved path instead of the trial's source.
    """
    return not state.session_trial and (
        state.config_path is not None or getattr(state.config, "config_path", None) is not None
    )


@router.get("")
async def get_config(request: Request) -> dict:
    """Return active application configuration and available directories."""
    state: ServerState = request.app.state.server_state
    return _config_response(state)


@router.post("/load")
async def load_config_endpoint(payload: LoadConfigRequest, request: Request) -> dict:
    """Load and apply a configuration file from disk."""
    state: ServerState = request.app.state.server_state
    config_path = Path(payload.config_path).expanduser().resolve()
    return apply_config_from_disk(state, config_path)


_ACCEPTED_DROP_SUFFIXES = (
    ".profiles",
    ".profiles.yaml",
    ".profiles.yml",
    ".yaml",
    ".yml",
)


@router.post("/load-content")
async def load_content_endpoint(payload: LoadContentRequest, request: Request) -> dict:
    """Apply a dropped configuration file as a session-only trial.

    The content is parsed in memory and swaps the live configuration.
    Nothing is written to disk and ``config_path`` stays untouched, so
    restart resolution is unaffected. ``active_directory`` IS re-derived
    from the new config exactly like a launch (search_dir → hostname
    match → first existing scan dir), because the extension/filter merge
    pipeline is keyed on that directory — keeping the previous one would
    evaluate the new config against a stale directory.
    """
    state: ServerState = request.app.state.server_state
    if not payload.filename.lower().endswith(_ACCEPTED_DROP_SUFFIXES):
        raise HTTPException(
            status_code=400,
            detail=f"Not a ProFiles configuration file: {payload.filename}",
        )

    try:
        loaded = ConfigReader.from_content(payload.content, display_name=payload.filename)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    state.config = loaded
    state.session_trial = True
    # Remember the raw payload (issue #97): parsing discards it, and it is
    # the only record GET /content can echo for a path-less trial.
    state.trial_content = payload.content
    state.active_directory = _choose_active_directory(loaded, None)
    # The re-derived selection is a plain path, never a group (#255).
    state.active_config_name = None
    response = _config_response(state)
    response["session_trial"] = True
    return response


@router.post("/create")
async def create_config_endpoint(payload: CreateConfigRequest, request: Request) -> dict:
    """Create a starter config in the requested directory."""
    state: ServerState = request.app.state.server_state
    target_dir = normalize_user_path(payload.directory)
    target_config = target_dir / ".profiles"

    if target_config.exists():
        raise HTTPException(
            status_code=400, detail=f"Configuration already exists at {target_config}"
        )

    result = propose_creation(
        target_dir,
        # The starter's search_dir: the session's filesystem anchor — the
        # primary scan root while a group is selected (#255), else the
        # active directory — or the policy default (home for launcher-style
        # starts). Never the process CWD (#191), never a group NAME: a
        # starter config must scan a real folder.
        search_dir=state.primary_active_directory() or default_search_directory(),
    )
    if result.status in {"SKIPPED", "FAILED"}:
        raise HTTPException(status_code=400, detail=result.message)

    loaded = ConfigReader(target_config).load()
    state.config = loaded
    state.session_trial = False
    state.config_path = target_config
    state.active_directory = _choose_active_directory(loaded, target_config)
    # The re-derived selection is a plain path, never a group (#255).
    state.active_config_name = None
    return _config_response(state)


@router.post("/template")
async def template_config_endpoint(request: Request) -> dict:
    """Render the starter configuration in memory; nothing written, no state change.

    In-memory render of the same content ``--init``/``propose_creation``
    writes to disk (the canonical starter template), powering the editor's
    New action. The two single-brace placeholders — ``{cwd}`` and
    ``{home}`` — are substituted with the active directory and the current
    user's home folder, so the rendered draft scans where the session points.
    """
    state: ServerState = request.app.state.server_state
    # default_search_directory over a bare CWD (issue #191): an unset
    # active directory under a launcher start resolves to the home folder
    # instead of System32 / the interpreter directory. The primary scan
    # root (#255) keeps a group NAME out of the rendered {cwd} — the
    # template placeholder must always be a real folder.
    cwd = str(default_search_directory(state.primary_active_directory()))
    home = Path.home().as_posix()
    return {
        "content": render_starter_template(cwd=cwd, home=home),
        "filename": ".profiles",
    }


@router.post("/reload")
async def reload_config_endpoint(request: Request) -> dict:
    """Re-read the active configuration file from disk.

    The active path is resolved exactly like launch time
    (``ServerState.active_config_path``), so Reload picks up edits made
    to the attached ``.profiles`` file without restarting the server.

    Emits CONFIG_RELOADED on success and CONFIG_RELOAD_FAILED on every
    failure path — missing file (404), unreadable file (422/500), and the
    ValueError-400 (issue #268 §7). A failure keeps the in-memory config.
    """
    state: ServerState = request.app.state.server_state
    config_path = state.active_config_path()

    if not config_path.exists():
        events.config_reload_failed(_LOGGER, path=str(config_path), error="config file not found")
        raise HTTPException(
            status_code=404,
            detail=f"Configuration file not found: {config_path}",
        )

    try:
        loaded = ConfigReader.from_content(
            _read_config_text(config_path),
            display_name=config_path.name,
        )
    except HTTPException as exc:
        events.config_reload_failed(_LOGGER, path=str(config_path), error=str(exc.detail))
        raise
    except ValueError as exc:
        events.config_reload_failed(_LOGGER, path=str(config_path), error=str(exc))
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    loaded.config_path = config_path
    state.config = loaded
    state.session_trial = False
    state.trial_content = None
    state.config_path = config_path
    state.active_directory = _choose_active_directory(loaded, config_path)
    # The re-derived selection is a plain path, never a group (#255).
    state.active_config_name = None
    events.config_reloaded(_LOGGER, path=str(config_path))
    response = _config_response(state)
    response["reloaded"] = True
    return response


@router.post("/validate")
async def validate_config_endpoint(payload: ValidateRequest) -> dict:
    """Validate editor content in memory; never applied to the session state.

    Returns ``{"valid": bool, "issues": [...]}`` rather than an HTTP error
    status, so invalid drafts reach the editor as data to display.
    """
    issues = validate_issues(payload.content)
    return {"valid": not issues, "issues": issues}


@router.get("/content")
async def get_config_content(request: Request) -> dict:
    """Return the active configuration file's text for the YAML editor.

    Responds ``{"filename", "content", "config_path", "session_trial",
    "content_hash"}``. ``content_hash`` is the SHA-256 of the served
    text (issue #116): the editor echoes it back on ``POST /save`` as
    its baseline so a concurrent external edit is refused with 409
    instead of silently clobbered. A session trial (config applied from
    dropped content) answers the text that was applied
    (``ServerState.trial_content``, issue #97) with
    ``session_trial=True`` and ``config_path=None`` — ``config_path``
    stays ``None`` so the stale CWD-resolved path never leaks, and
    ``filename`` carries the config's display name. A
    recorded-but-missing file answers 404.
    """
    state: ServerState = request.app.state.server_state
    if not has_disk_path(state):
        content = state.trial_content or ""
        return {
            "filename": state.config.title or "session-trial",
            "content": content,
            "config_path": None,
            "session_trial": True,
            "content_hash": content_hash(content),
        }

    config_path = state.active_config_path()
    if not config_path.exists():
        raise HTTPException(
            status_code=404,
            detail=f"Configuration file not found: {config_path}",
        )

    content = _read_config_text(config_path)
    return {
        "filename": config_path.name,
        "content": content,
        "config_path": str(config_path),
        "session_trial": False,
        "content_hash": content_hash(content),
    }


@router.post("/save")
async def save_config_endpoint(payload: SaveRequest, request: Request) -> dict:
    """Write editor content to the active config file and apply it.

    Gate order: session-trial refusal (:func:`has_disk_path`) →
    staleness guard → :func:`validate_issues` → 400 with the issues list
    when invalid and not ``force`` → atomic write (temp file +
    :func:`os.replace`, issue #116) → :func:`apply_config_from_disk`,
    so the live configuration is always re-read from what is on disk.
    ``force=True`` is the escape hatch that lets a broken draft reach the
    disk (it will load as defaults until fixed); without it, bad YAML
    never touches the file.

    The staleness guard (issue #116) fires only when the client sends
    ``baseline_hash``: when the on-disk file's hash no longer matches —
    an external edit landed between the editor's load and this Save —
    the write is refused with **409** instead of silently clobbered;
    ``overwrite_changes=True`` answers the user's "overwrite anyway"
    decision and lets the write through. Older callers that send no
    baseline keep the legacy no-check behaviour.

    Returns ``{"status": "SAVED", "path": str, "config": <config dict>,
    "content_hash": str}`` — the hash of what was written, the next
    save's baseline; the apply step clears ``session_trial``, anchoring
    the saved config to its file.
    """
    state: ServerState = request.app.state.server_state
    if not has_disk_path(state):
        raise HTTPException(
            status_code=400,
            detail="Cannot save: the active configuration is a session trial "
            "with no file on disk. Load or create a configuration first.",
        )

    config_path = state.active_config_path()

    if payload.baseline_hash is not None and not payload.overwrite_changes:
        if not config_path.exists():
            raise HTTPException(
                status_code=409,
                detail=f"Configuration file not found on disk: {config_path}. "
                "It was deleted or moved since it was loaded.",
            )
        on_disk_hash = content_hash(_read_config_text(config_path))
        if on_disk_hash != payload.baseline_hash:
            raise HTTPException(
                status_code=409,
                detail="The configuration file changed on disk since it was "
                "loaded (edited externally?). Saving would overwrite those "
                "changes.",
            )

    issues = validate_issues(payload.content)
    if issues and not payload.force:
        raise HTTPException(status_code=400, detail=issues)

    _write_config_text(config_path, payload.content)
    config = apply_config_from_disk(state, config_path)
    return {
        "status": "SAVED",
        "path": str(config_path),
        "config": config,
        "content_hash": content_hash(payload.content),
    }


SAVE_AS_EXTENSIONS = (".profiles", ".profiles.yaml")


@router.post("/save-as")
async def save_as_config_endpoint(payload: SaveAsRequest, request: Request) -> dict:
    """Write editor content to a new config file and apply it.

    Unlike :func:`save_config_endpoint`, save-as is anchored to a
    user-supplied directory and filename, so it works both to copy a
    disk-anchored config and to anchor a session trial onto disk. Gate
    order: filename hygiene (:func:`_is_safe_filename` — no separators,
    dot segments, or empty names) → extension whitelist
    (:data:`SAVE_AS_EXTENSIONS`) → :func:`normalize_user_path` +
    directory existence → existence/overwrite guard (409 when the target
    exists without ``overwrite=True``) → :func:`validate_issues` → 400
    with the issues list when invalid and not ``force`` → atomic write
    (temp file + :func:`os.replace`, issue #116) →
    :func:`apply_config_from_disk`, so the live configuration is
    always re-read from what is on disk (which also clears
    ``session_trial``).

    No baseline staleness check here (unlike ``POST /save``): the
    editor's baseline describes the file it loaded, not the save-as
    target — the existing-target 409 above is the guard for that path.

    Returns ``{"status": "SAVED", "path": str, "config": <config dict>,
    "content_hash": str}``, the same shape as ``POST /save``.
    """
    state: ServerState = request.app.state.server_state

    if not _is_safe_filename(payload.filename):
        raise HTTPException(
            status_code=400,
            detail=f"Invalid configuration file name: {payload.filename}",
        )

    if not payload.filename.lower().endswith(SAVE_AS_EXTENSIONS):
        raise HTTPException(
            status_code=400,
            detail=f"Not a ProFiles configuration file: {payload.filename}. "
            f"Allowed extensions: {', '.join(SAVE_AS_EXTENSIONS)}",
        )

    target_dir = normalize_user_path(payload.directory)
    if not target_dir.exists() or not target_dir.is_dir():
        raise HTTPException(status_code=400, detail="Directory does not exist")

    target = target_dir / payload.filename
    if target.exists() and not payload.overwrite:
        raise HTTPException(
            status_code=409,
            detail=f"Configuration already exists at {target}. "
            "Retry with overwrite=true to replace it.",
        )

    issues = validate_issues(payload.content)
    if issues and not payload.force:
        raise HTTPException(status_code=400, detail=issues)

    _write_config_text(target, payload.content)
    config = apply_config_from_disk(state, target)
    return {
        "status": "SAVED",
        "path": str(target),
        "config": config,
        "content_hash": content_hash(payload.content),
    }


@router.post("/select-directory")
async def select_directory(payload: SelectDirectoryRequest, request: Request) -> dict:
    """Update the active selection: a config name or a plain directory.

    Resolution order (#255): ① the posted value is normalized; ② it is
    resolved against the configuration with
    :func:`~profiles.core.config.service.resolve_selection`, so a config
    NAME wins over a path interpretation; ③ a multi-folder group (a name
    matching a config with more than one scan path) commits the NAME as
    the selection echo and the group's primary (first existing) scan root
    as the filesystem path — refused with 400 when no root exists; ④
    anything else (plain path, single-folder name → its path, unknown
    value) keeps the historical behaviour exactly: the target must be an
    existing directory or the legacy ``"Directory does not exist"`` 400
    is raised. Single-folder selections are therefore byte-identical to
    the pre-#255 endpoint.
    """
    state: ServerState = request.app.state.server_state
    # ① Normalize first: resolve_selection is pure and expects a
    # normalized value.
    normalized = normalize_user_path(payload.directory)
    # ② A config name match takes precedence over the path reading.
    resolution = resolve_selection(state.config, str(normalized))
    # ③ Group selection (#255): commit the NAME as the echo and the
    # group's primary scan root as the filesystem anchor. A group with no
    # existing root is refused — it must never become the active
    # selection.
    if resolution is not None and resolution.config_name is not None:
        if resolution.primary is None:
            raise HTTPException(status_code=400, detail="Directory does not exist")
        state.active_config_name = resolution.config_name
        state.active_directory = Path(resolution.primary)
        return _config_response(state)
    # ④ Plain path or single-folder name (→ its scan path): the
    # historical behaviour, unchanged. A picked directory is a plain path
    # selection, never a group (#255): the echo reverts from the group
    # name to the selected path.
    state.active_config_name = None
    path = Path(resolution.primary) if resolution is not None and resolution.primary else normalized
    if not path.exists() or not path.is_dir():
        raise HTTPException(status_code=400, detail="Directory does not exist")
    state.active_directory = path
    return _config_response(state)
