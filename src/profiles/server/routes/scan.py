"""Scanner endpoints with scan execution and result retrieval."""

from __future__ import annotations

import asyncio
import json
import logging
import re
from collections.abc import Callable
from pathlib import Path
from typing import Any, Literal

from fastapi import APIRouter, HTTPException, Query, Request
from pydantic import BaseModel, Field
from sse_starlette.sse import EventSourceResponse

from profiles.core.config.models import AppConfig
from profiles.core.config.service import resolve_commit_pair, resolve_selection
from profiles.core.environment.matcher import select_most_specific_pattern
from profiles.core.processing import scanner
from profiles.core.processing.column_extractor import ATTRIBUTE_KEYWORDS
from profiles.core.processing.file_metadata import FileAttrs
from profiles.core.processing.watcher import DirectoryWatcher
from profiles.core.telemetry import events
from profiles.server.state import ServerState
from profiles.utils.path_utils import normalize_user_path

router = APIRouter(prefix="/api/scan", tags=["scan"])

# Telemetry logger (issue #257): watch lifecycle and skipped-root events
# go to the "profiles" logger — same module-level lookup as state.py.
_LOGGER = logging.getLogger("profiles")

# Attribute keyword → :class:`FileAttrs` field read for typed sorting.
# ``ATTRIBUTE_KEYWORDS`` (core) gates which keywords resolve at all; this
# map is the authority for the raw stat field each keyword sorts on.
_ATTR_FIELD_BY_KEYWORD: dict[str, str] = {
    "size": "size_bytes",
    "size_bytes": "size_bytes",
    "modified": "mtime",
    "created": "birthtime",
}


class ScanRequest(BaseModel):
    """Body of a scan request (#240).

    ``recursive`` / ``max_depth`` are ``None`` when the client did not send
    them (stale clients send neither): :func:`execute_scan` derives the
    effective intent — an explicit ``max_depth`` wins and implies recursion
    for any depth above 1, ``recursive`` alone keeps the legacy checkbox
    meaning, and neither field defaults to today's recursive scan.
    """

    directory: str = ""
    extension: str = ""
    filter_text: str = ""
    recursive: bool | None = None
    # No upper bound: the API accepts any depth >= 1 — the 25-entry cap is
    # UI-side (the dropdown only offers that many).
    max_depth: int | None = Field(default=None, ge=1)
    # Scan attribution (#268 §2): WHY this scan ran. Validated — an unknown
    # value is a 422 before the endpoint runs. Absent (old dists, cURL, CLI)
    # defaults to "user", which keeps the ``trigger=`` field off the log line.
    trigger: Literal["user", "watch", "barcode", "auto"] = "user"


def _resolve_scan_roots(
    state: ServerState, directory: str
) -> tuple[list[Path], list[Path], list[str]]:
    """Commit the scanned selection and partition its roots (#255).

    The scanned value is *directory* when the client sent one, else the
    committed selection (config group name or plain path). It resolves
    through the shared commit pair policy
    (:func:`~profiles.core.config.service.resolve_commit_pair` — the same
    policy the server's startup block and the desktop launcher apply): a
    config-group match commits its NAME as the echo and its primary
    (first existing) scan root as the filesystem anchor; a plain path or
    single-folder name re-commits a plain path byte-identically to the
    pre-#255 route — an explicit directory verbatim-normalized (resolved
    to its scan path when the name owns one), a bodyless scan keeps the
    current one.

    Returns:
        ``(roots, existing_roots, missing)`` — every root the committed
        selection covers, the ones existing on disk (the scan walks
        these), and the missing ones as strings (named in warnings or the
        zero-existing refusal, never silently dropped).
    """
    if directory:
        normalized = str(normalize_user_path(directory))
    else:
        normalized = state.active_config_name or (
            str(state.active_directory) if state.active_directory else ""
        )
    group_name, primary = resolve_commit_pair(state.config, normalized)
    if group_name is not None:
        state.active_config_name = group_name
        # The group's filesystem anchor: its primary root when one exists,
        # the committed value otherwise (a dead group 400s in the caller —
        # after the watch bookkeeping has run and stopped a live watch).
        state.active_directory = primary if primary is not None else Path(normalized)
    else:
        # Plain path / single-folder name: the echo reverts to a plain
        # path (#255).
        state.active_config_name = None
        if directory:
            state.active_directory = (
                primary if primary is not None else normalize_user_path(directory)
            )

    # Every root the committed selection covers, partitioned by existence.
    resolution = resolve_selection(state.config, normalized)
    if resolution is not None:
        roots = [Path(p) for p in resolution.roots]
    else:
        roots = [state.active_directory] if state.active_directory else []
    existing_roots = [r for r in roots if r.exists()]
    missing_roots = [r for r in roots if not r.exists()]
    for missing_root in missing_roots:
        # DEBUG trace (issue #257): the root is filtered out of the walk;
        # the log names it so the response warning and profiles.log agree.
        events.scan_root_skipped(_LOGGER, root=str(missing_root), reason="folder does not exist")
    return (roots, existing_roots, [str(r) for r in missing_roots])


@router.post("")
async def execute_scan(payload: ScanRequest, request: Request) -> dict:
    """Execute dynamic scan on the active directory and cache results.

    Resolves the scanned selection first (#255): an explicit
    ``payload.directory`` or the committed selection (config group name or
    path) resolves against the configuration through the shared commit
    policy — a config-group match commits its NAME as the echo and its
    primary (first existing) scan root as the filesystem anchor, anything
    else re-commits a plain path exactly as before. The scan then walks
    EVERY root the selection covers, merged and deduplicated; missing
    roots are named in the response ``warning`` (or refuse the scan with
    400 when none exists).

    Derives the scan intent from ``max_depth`` / ``recursive`` (#240): an
    explicit depth wins and implies recursion above depth 1; the legacy
    checkbox applies when no depth was sent; neither field keeps today's
    recursive meaning. The derived intent — not the raw payload fields —
    feeds the watch bookkeeping below and the scan call.

    Keeps the watch in step with the scan (#223): records the derived
    recursion/depth intent, re-targets a running watcher onto the scanned
    directory, and stops the watch when the scanned directory is missing.
    """
    state: ServerState = request.app.state.server_state
    state.scan_generation += 1
    scan_generation = state.scan_generation
    # Reset BEFORE any early return so every scan start — including the
    # missing-directory one — begins the progress strip from zero (#152).
    state.scan_progress_count = 0

    # Selection commit + root partition (#255): the scan walks every root
    # the committed selection covers, merged and deduplicated.
    roots, existing_roots, missing = _resolve_scan_roots(state, payload.directory)

    # Derived scan intent (#240) — ONE derivation, before any use. An
    # explicit max_depth wins (depth 1 IS root-only); the legacy checkbox
    # applies when no depth was sent; neither field keeps the meaning the
    # old Pydantic default (recursive=True) gave absence.
    if payload.max_depth is not None:
        eff_recursive = payload.max_depth > 1
        max_depth_override: int | None = payload.max_depth
    elif payload.recursive is not None:
        eff_recursive = payload.recursive
        max_depth_override = None
    else:
        eff_recursive = True  # today's absence meaning (Pydantic default was True)
        max_depth_override = None

    # Watch re-target (issue #223; refined by the final review; #240;
    # per-root set #255): a scan keeps a running watch in step with the
    # scanned selection — but a scan of the SAME roots with UNCHANGED
    # search intent skips the stop/start cycle entirely: restarting on
    # every rescan was needless churn, and every stop is a thread join
    # (the costliest thing a route can do — hence the to_thread hops
    # below keep that wait off the event loop). The intent compared here
    # is the DERIVED one (eff_recursive plus the picked depth), not the
    # raw payload fields: a depth pick alone must re-target the probes
    # onto the boundary the scan walks (#240). When the intent changed or
    # the root set moved, the whole set is rebuilt onto the roots the
    # scan walks (a full restart IS the re-target: it re-baselines the
    # snapshots and re-resolves the per-directory boundaries), or stops
    # when no root exists so no poller is left watching a missing
    # directory. A vanished root with an unchanged set and intent is the
    # watcher's own error path, not this branch's. The helpers serialize
    # on ``watch_ops_lock``; no outer lock here (double-acquire on a
    # non-reentrant Lock deadlocks).
    same_watch_target = (
        [watcher.directory for watcher in state.watchers] == existing_roots
        and eff_recursive == state.watch_recursive
        and payload.max_depth == state.watch_max_depth
    )
    state.watch_recursive = eff_recursive
    state.watch_max_depth = payload.max_depth
    if state.watchers and not same_watch_target:
        if not existing_roots:
            await asyncio.to_thread(
                _stop_watchers, state, error="Watch stopped: directory does not exist"
            )
        else:
            await asyncio.to_thread(
                _start_watchers,
                state,
                roots=existing_roots,
                recursive=eff_recursive,
                max_depth_override=max_depth_override,
            )

    # A group with no living root refuses the scan (#255) — AFTER the
    # watch bookkeeping above, so a running watch targeting the dead
    # anchor was already stopped by the dead-root branch with the same
    # error string. The message names every missing folder.
    if len(roots) > 1 and not existing_roots:
        raise HTTPException(
            status_code=400,
            detail=f"None of the {len(roots)} folders exists: {', '.join(missing)}",
        )

    scan_directory = state.active_directory
    if not scan_directory:
        raise HTTPException(status_code=400, detail="Active directory is not set")

    if not scan_directory.exists():
        if scan_generation == state.scan_generation:
            state.cached_results = []
            state.scan_in_progress = False
        return {
            "count": 0,
            "directory": str(scan_directory),
            "warning": "Directory does not exist",
        }

    state.scan_in_progress = True

    def _push_progress(count: int) -> None:
        # Generation-guarded: late callbacks from a superseded scan must
        # not pollute a newer scan's counter (#152).
        if scan_generation == state.scan_generation:
            state.scan_progress_count = count

    try:
        # Multi-root scan (#255): every surviving root in one merged,
        # deduplicated pass. A single surviving root keeps today's exact
        # scalar call form (byte-identical single-folder behavior — the
        # dedupe gate stays off and mocks keyed on the str form hold).
        scan_directories: str | list[str] = (
            str(existing_roots[0]) if len(existing_roots) == 1 else [str(r) for r in existing_roots]
        )
        results = await asyncio.to_thread(
            scanner.scan_and_process_dynamic,
            directories=scan_directories,
            config=state.config,
            extension=payload.extension,
            filter_text=payload.filter_text,
            recursive=eff_recursive,
            # The derived intent (#240) is explicit user intent: recursion
            # is governed by the derived recursive/depth alone, and an
            # explicit depth wins over the config chain for this scan
            # (#253 removed the recursive_search config fallback).
            recursive_override=eff_recursive,
            max_depth_override=max_depth_override,
            column_names=state.config.column_names,
            columns=state.config.columns,
            on_progress=_push_progress,
            # Scan attribution (#268 §2): the validated payload value
            # threads to the SCAN_COMPLETE line ("user" renders nothing).
            trigger=payload.trigger,
        )
        if scan_generation == state.scan_generation:
            state.cached_results = results
        response: dict = {"count": len(results), "directory": _selection_label(state)}
        if missing:
            # Partially dead group (#255): the live roots were scanned; the
            # dead ones are named so nothing disappears silently.
            response["warning"] = (
                f"{len(missing)} of {len(roots)} folders do not exist: {', '.join(missing)}"
            )
        return response
    finally:
        if scan_generation == state.scan_generation:
            state.scan_in_progress = False


class WatchRequest(BaseModel):
    """Body of the watch-mode toggle.

    Enable keeps today's semantics (recursion flag only, config-chain
    depth): the depth a scan picks re-targets the watcher on the next
    scan (#240).
    """

    enabled: bool
    recursive: bool = True


def _detach_watchers(state: ServerState) -> list[DirectoryWatcher]:
    """Swap the active watcher set out of state under the cheap state lock.

    Returns the detached watchers (possibly empty). The caller owns
    stopping them — outside ``_watch_lock``, per the join discipline
    documented on :func:`_stop_watchers`.
    """
    with state._watch_lock:  # pylint: disable=protected-access
        watchers = state.watchers
        state.watchers = []
        return watchers


def _watcher_error_exit(state: ServerState, owner: DirectoryWatcher, message: str) -> None:
    """Identity-checked, join-free error teardown (watcher-thread side).

    ``on_error`` fires on the watcher's own thread as it exits — joining
    there is pointless, and any lock held across a join here would
    deadlock the stop path (final review, #223). Remove ONLY the failing
    watcher, and only while it is STILL in the set: a replacement started
    in the meantime must not be cleared by a stale error. With several
    roots the remaining pollers keep running (graceful degradation, #255)
    — the watch un-toggles only when the failing one was the last.

    The removal emits WATCH_ERROR with the dead root, the message and the
    surviving watcher count (issue #257); the log line is written OUTSIDE
    ``_watch_lock`` so the cheap lock stays a state swap.
    """
    with state._watch_lock:  # pylint: disable=protected-access
        if not any(watcher is owner for watcher in state.watchers):
            return
        state.watchers = [w for w in state.watchers if w is not owner]
        state.watch_error = message
        remaining = len(state.watchers)
    events.watch_error(_LOGGER, root=str(owner.directory), error=message, remaining=remaining)


def _stop_watchers(state: ServerState, *, error: str | None = None) -> None:
    """Stop the active watch set and record or clear its error state.

    Join discipline (final review, #223): the lifecycle serializes under
    ``state.watch_ops_lock``; ``_watch_lock`` guards only the brief state
    swap and is NEVER held across ``watcher.stop()``'s thread join — a
    watcher callback needing it mid-join would otherwise stall the stop
    until the join timeout (and, called from the event loop, freeze every
    route with it). Callers running on the event loop must hop to a
    worker thread (``asyncio.to_thread``) before invoking this helper.
    """
    with state.watch_ops_lock:  # pylint: disable=protected-access
        old = _detach_watchers(state)
        with state._watch_lock:  # pylint: disable=protected-access
            state.watch_error = error
        if old:
            # Transition log (issue #257): only a real stop logs — a no-op
            # disable is not a state change. The reason separates a user
            # disable (none) from a dead-directory stop.
            events.watch_disabled(_LOGGER, roots=len(old), reason=error or "")
        for watcher in old:
            watcher.stop()


def _start_watchers(
    state: ServerState,
    *,
    roots: list[Path],
    recursive: bool,
    max_depth_override: int | None = None,
) -> None:
    """Start (or replace) the per-root watcher set (#255).

    One :class:`DirectoryWatcher` per root in *roots* — the roots the
    caller already filtered to the selection's existing ones (a
    single-root enable may still pass a missing root: shipped
    enable-then-error). Each probe's depth and excludes come from
    :func:`scanner.effective_search_boundary` — the same merge that
    governs a scan of the same root; *max_depth_override* (a scan's depth
    pick, #240) threads through so every probe samples the depth the scan
    walks (``None`` defers to the config chain, as on enable). Same join
    discipline as :func:`_stop_watchers` (:func:`_detach_watchers`, ops
    lock, joins outside ``_watch_lock``); the new list is stored BEFORE
    the previous watchers are joined, so the watch never gaps to "off"
    during a replacement, and a change noticed by an outgoing poller in
    that overlap still bumps ``watch_seq`` (it was a real change).
    Callbacks capture *state* only: the shared ``on_change`` bumps
    ``watch_seq`` under the cheap lock (the watcher-thread contract),
    while each root's ``on_error`` closes over that root's OWN error box
    via default-arg capture — the loop-closure trap: a plain closure would
    leave every watcher identity-checking the LAST loop iteration's
    watcher. ``on_error`` runs the join-free identity-checked teardown
    (:func:`_watcher_error_exit`). A fresh start clears a stale
    ``watch_error``.
    """
    with state.watch_ops_lock:  # pylint: disable=protected-access
        old = _detach_watchers(state)
        with state._watch_lock:  # pylint: disable=protected-access
            state.watch_error = None

        def _on_change() -> None:
            with state._watch_lock:  # pylint: disable=protected-access
                state.watch_seq += 1

        new_watchers: list[DirectoryWatcher] = []
        for root in roots:
            depth, exclude_dirs = scanner.effective_search_boundary(
                str(root), state.config, recursive=recursive, max_depth_override=max_depth_override
            )
            # ``error_box`` bridges construction order: ``DirectoryWatcher``
            # takes ``on_error`` at construction, but the identity check
            # needs the instance — filled before ``start()``, so the first
            # possible error always sees it. The ``_box=error_box`` default
            # argument binds THIS iteration's box: each watcher's error
            # exit removes ITSELF, never the last loop variable.
            error_box: list[DirectoryWatcher] = []

            # The mutable default IS the loop-closure fix: default-arg
            # capture binds THIS iteration's box object (filled with the
            # instance right after construction).
            def _on_error(  # pylint: disable=dangerous-default-value
                message: str,
                *,
                _box: list[DirectoryWatcher] = error_box,
            ) -> None:
                _watcher_error_exit(state, _box[0], message)

            watcher = DirectoryWatcher(
                root,
                exclude_dirs=exclude_dirs,
                max_depth=depth,
                on_change=_on_change,
                on_error=_on_error,
            )
            error_box.append(watcher)
            new_watchers.append(watcher)

        for watcher in new_watchers:
            watcher.start()
        with state._watch_lock:  # pylint: disable=protected-access
            state.watchers = new_watchers
        # WATCH_ENABLED (issue #257): the watched root count, covering both
        # a user enable and a scan's re-target onto changed roots/intent.
        events.watch_enabled(_LOGGER, roots=len(new_watchers))
        for watcher in old:
            watcher.stop()  # Join outside ``_watch_lock`` (ops lock only).


def _slowest_interval_s(state: ServerState) -> float | None:
    """Slowest root's current adaptive interval (``None`` when not watching, #255).

    The reported cadence is the ``max`` across the watcher set: the
    slowest root paces how fresh the whole watch can be, so clients
    polling on it never miss a change on any root.
    """
    return max((watcher.interval_s for watcher in state.watchers), default=None)


@router.post("/watch")
async def set_watch_mode(payload: WatchRequest, request: Request) -> dict:
    """Enable or disable watch mode on the committed selection (#255).

    Single-root selections keep today's semantics: the root is started
    even when missing — it errors on its own first walks (shipped
    enable-then-error). A config-group selection starts one watcher per
    EXISTING root only: when none exists the watch simply stays off (200,
    no HTTP error) with ``watch_error`` naming every folder, and a
    partially dead group names its skipped roots in ``watch_error`` and
    the response ``warning``. Returns the resulting watching state and
    the slowest watcher's current adaptive interval (``None`` when not
    watching).
    """
    state: ServerState = request.app.state.server_state
    if payload.enabled:
        active_directory = state.active_directory
        if not active_directory:
            raise HTTPException(status_code=400, detail="Active directory is not set")
        # Record the recursion intent on enable too (#223): enable-with-
        # recursive-false must mirror the non-recursive boundary on a
        # later re-enable, exactly like a scan does.
        state.watch_recursive = payload.recursive
        # Resolve the enabled selection (#255): the committed group name,
        # else the plain path — the same roots a scan of the selection
        # would cover.
        selection_value = state.active_config_name or str(active_directory)
        resolution = resolve_selection(state.config, selection_value)
        roots: list[Path] = (
            [Path(p) for p in resolution.roots] if resolution is not None else [active_directory]
        )
        if len(roots) > 1:
            # Group selection (#255): one watcher per EXISTING root.
            existing_roots = [root for root in roots if root.exists()]
            missing_roots = [root for root in roots if not root.exists()]
            missing = [str(root) for root in missing_roots]
            for missing_root in missing_roots:
                # DEBUG trace (issue #257): the watch set skips dead roots
                # exactly like a scan does; log agrees with the warning.
                events.scan_root_skipped(
                    _LOGGER, root=str(missing_root), reason="folder does not exist"
                )
            if not existing_roots:
                # A fully-dead group stays off — a 200, not an HTTP error.
                message = f"None of the {len(roots)} folders exists: {', '.join(missing)}"
                await asyncio.to_thread(_stop_watchers, state, error=message)
                return {"watching": False, "interval_s": None, "warning": message}
            # to_thread hop (final review, #223): the start/stop lifecycle
            # can join poller threads — that wait must never block the
            # event loop every route and the SSE tick share.
            await asyncio.to_thread(
                _start_watchers, state, roots=existing_roots, recursive=payload.recursive
            )
            response: dict = {
                "watching": bool(state.watchers),
                "interval_s": _slowest_interval_s(state),
            }
            if missing:
                message = (
                    f"{len(missing)} of {len(roots)} folders do not exist: {', '.join(missing)}"
                )
                with state._watch_lock:  # pylint: disable=protected-access
                    state.watch_error = message
                response["warning"] = message
            return response
        # Single root: shipped enable-then-error, byte-for-byte — the root
        # is started even when missing; its own first walks raise the
        # error and the teardown un-toggles the watch.
        await asyncio.to_thread(_start_watchers, state, roots=roots, recursive=payload.recursive)
        return {"watching": bool(state.watchers), "interval_s": _slowest_interval_s(state)}
    await asyncio.to_thread(_stop_watchers, state)
    return {"watching": bool(state.watchers), "interval_s": _slowest_interval_s(state)}


def _sort_key(column: str) -> Callable[[Any], Any]:
    """Build a case-insensitive natural sort key for a scan result column.

    Values are text extracted from the file name or the extracted columns, so
    digit runs compare numerically: ``item2`` sorts before ``item10``. Rows
    whose column value is missing or identical fall back to the file name,
    which keeps large scans usefully ordered instead of leaving ties in
    arbitrary scan order.
    """

    def natural(text: str) -> list[int | str]:
        return [int(part) if part.isdigit() else part.lower() for part in re.split(r"(\d+)", text)]

    def key(row: Any) -> tuple[list[int | str], list[int | str]]:
        return (natural(_column_value(row, column)), natural(_row_filename(row)))

    return key


def _row_filename(row: Any) -> str:
    """Return the file name of a scan result row as a string."""
    path = getattr(row, "path", None)
    return Path(path).name if path is not None else str(row)


def _column_value(row: Any, column: str) -> str:
    """Return the display value of *row* for *column* as a string."""
    values = getattr(row, "column_values", None) or {}
    value = values.get(column)
    if value is None or value == "":
        value = _row_filename(row)
    return str(value)


def _attr_field(column: str, config: AppConfig | None) -> str | None:
    """Return the :class:`FileAttrs` field backing *column*, else ``None``.

    A column is attribute-backed when its configured ``match`` keyword is
    one of the core ``ATTRIBUTE_KEYWORDS`` (``size``, ``size_bytes``,
    ``modified``, ``created``); the returned field names the raw stat value
    that typed sorting must use. Unconfigured columns, plain regex columns
    and missing configurations yield ``None`` so the caller keeps its
    natural-text sort.
    """
    if config is None:
        return None
    rule = config.columns.get(column)
    if rule is None:
        return None
    keyword = str(getattr(rule, "match", "")).lower()
    if keyword not in ATTRIBUTE_KEYWORDS:
        return None
    return _ATTR_FIELD_BY_KEYWORD.get(keyword)


def _attrs_payload(attrs: FileAttrs | None) -> dict[str, int | float] | None:
    """Serialize a row's stat snapshot for the JSON payload.

    Returns ``None`` for rows without a snapshot (the scan never statted
    the file) so the web client can render the cell as empty.
    """
    if attrs is None:
        return None
    return {
        "size_bytes": attrs.size_bytes,
        "mtime": attrs.mtime,
        "birthtime": attrs.birthtime,
    }


def _sorted_results(
    cached: list[Any],
    sort_by: str | None,
    descending: bool,
    config: AppConfig | None,
) -> tuple[list[Any], bool]:
    """Order *cached* for *sort_by* and report whether any row moved.

    An attribute-backed column sorts on the raw :class:`FileAttrs` field
    (``900 KB`` ranks below ``10 MB`` by bytes, not by text); rows without
    a snapshot trail the sorted rows in *both* directions. Other columns
    keep the natural-text key; an unknown column leaves the list in scan
    order.

    Returns:
        The ordered list and ``sort_applied`` — ``True`` only when the
        sort actually reordered at least one row.
    """
    attr_field = _attr_field(sort_by, config) if sort_by else None
    if attr_field is not None:
        with_attrs = [r for r in cached if getattr(r, "attrs", None) is not None]
        without_attrs = [r for r in cached if getattr(r, "attrs", None) is None]
        with_attrs.sort(key=lambda row: getattr(row.attrs, attr_field), reverse=descending)
        return with_attrs + without_attrs, bool(with_attrs)
    if sort_by and any(sort_by in (getattr(r, "column_values", None) or {}) for r in cached):
        return sorted(cached, key=_sort_key(sort_by), reverse=descending), True
    return cached, False


@router.get("/results")
async def get_scan_results(
    request: Request,
    offset: int = Query(default=0, ge=0),
    limit: int | None = Query(default=None, ge=1, le=50_000),
    sort_by: str | None = Query(default=None),
    sort_dir: Literal["asc", "desc"] | None = Query(default=None),
    find_path: str | None = Query(default=None),
) -> dict:
    """Return cached scan results formatted for table rendering.

    Supports pagination via ``offset`` / ``limit`` so the frontend never has
    to serialise tens of thousands of rows at once. When ``limit`` is omitted
    the full list is returned (backwards compatible).

    Sorting is applied to the *whole* cached result set before paging, so
    pages fetched later keep the requested order. When ``sort_by`` names a
    column that does not exist, the list is left in scan order.

    An attribute-backed column (``match`` resolves to a stat keyword) sorts
    on the raw :class:`FileAttrs` field instead of the rendered text; see
    :func:`_sorted_results` for the ordering contract.

    When ``find_path`` is given, the response short-circuits to
    ``{"count": int, "offset": int}`` — the row's position in the ordered
    set (``-1`` when absent) with no ``items`` key (#218 selection
    preservation).
    """
    state: ServerState = request.app.state.server_state
    total = len(state.cached_results)

    # ``sort_dir == "desc"`` is inlined (single use) to keep the local count
    # within the pylint budget — the find_path parameter is the 20th.
    cached, sort_applied = _sorted_results(
        state.cached_results, sort_by, sort_dir == "desc", state.config
    )

    # Selection lookup (#218): the client only wants a row's offset in the
    # ordered set — skip item serialization so huge caches answer without
    # building thousands of dicts.
    if find_path is not None:
        return {
            "count": total,
            "offset": next(
                (i for i, row in enumerate(cached) if str(getattr(row, "path", "")) == find_path),
                -1,
            ),
        }

    page = cached if limit is None else cached[offset : offset + limit]

    hook_patterns = list(state.config.launch_hooks.keys()) if state.config.launch_hooks else []

    items = []
    for r in page:
        file_path = getattr(r, "path", None)
        path_obj = Path(file_path) if file_path is not None else None
        fname = path_obj.name if path_obj else str(r)
        col_vals = getattr(r, "column_values", {})
        matched_hook = select_most_specific_pattern(hook_patterns, fname) if hook_patterns else None
        items.append(
            {
                "filename": fname,
                "path": str(path_obj) if path_obj else "",
                "column_values": col_vals,
                "rel_path": getattr(r, "rel_path", ""),
                "has_hook": bool(matched_hook),
                "hook_pattern": matched_hook,
                "attrs": _attrs_payload(getattr(r, "attrs", None)),
            }
        )
    response: dict = {
        "count": total,
        "in_progress": state.scan_in_progress,
        "items": items,
    }
    if limit is not None:
        response["offset"] = offset
        response["limit"] = limit
        response["has_more"] = offset + len(items) < total
    if sort_applied:
        response["sort_by"] = sort_by
        response["sort_dir"] = sort_dir or "asc"
    return response


def _selection_label(state: ServerState) -> str:
    """Display label for the committed scan selection (#255).

    A committed config GROUP echoes ``"<name> (N folders)"`` — N is the
    named config's non-empty scan-path count (the roots a group scan
    covers), so the label stays honest about a multi-root scan even
    though the filesystem anchor is only the primary root. Anything else
    keeps today's value: ``str(active_directory)``, empty when unset.
    """
    name = state.active_config_name
    if name:
        resolution = resolve_selection(state.config, name)
        if resolution is not None and len(resolution.roots) > 1:
            return f"{name} ({len(resolution.roots)} folders)"
    return str(state.active_directory) if state.active_directory else ""


def scan_status_payload(state: ServerState) -> dict:
    """Build one `status` SSE event payload from the current scan state."""
    return {
        "in_progress": state.scan_in_progress,
        "count": len(state.cached_results),
        "progress": state.scan_progress_count,
        "directory": _selection_label(state),
        "watching": bool(state.watchers),
        "watch_interval_s": _slowest_interval_s(state),
        "watch_seq": state.watch_seq,
        "watch_error": state.watch_error,
    }


@router.get("/events")
async def scan_events(request: Request) -> EventSourceResponse:
    """Server-Sent Events streaming scan status."""
    state: ServerState = request.app.state.server_state

    async def event_generator():
        while True:
            if await request.is_disconnected():
                break
            # Pre-serialize: the installed sse-starlette str()-ifies dict
            # payloads (Python repr, unparseable by browser EventSource
            # clients — the reason this endpoint was dead surface in #143).
            yield {
                "event": "status",
                "data": json.dumps(scan_status_payload(state)),
            }
            await asyncio.sleep(1.0)

    return EventSourceResponse(event_generator())
