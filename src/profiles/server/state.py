"""Shared runtime state for ProFiles FastAPI server."""

from __future__ import annotations

import logging
import threading
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Protocol

from profiles.core.config.io.yaml_io import find_config_file
from profiles.core.config.models import AppConfig
from profiles.core.config.service import resolve_selection
from profiles.core.paths import default_config_path
from profiles.core.processing.watcher import DirectoryWatcher
from profiles.core.telemetry import events

_MAX_EXTERNAL_EVENTS = 50

# Server-side telemetry logger (the "profiles" logger writes profiles.log);
# same module-level lookup as server/app.py.
_LOGGER = logging.getLogger("profiles")


class BindableServer(Protocol):
    """The subset of ``BackgroundServer`` the route layer touches.

    Declared here so ``server/routes`` can type the registered server
    without importing ``profiles.desktop`` (desktop imports server; the
    reverse would be a layering cycle).
    """

    @property
    def is_running(self) -> bool: ...

    @property
    def host(self) -> str: ...

    def rebind(self, host: str) -> None: ...


@dataclass
class ServerState:
    """Holds active application configuration and cached scan results."""

    config: AppConfig
    active_directory: Path | None = None
    # Committed selection when it is a config GROUP (#255): the config's
    # display name, so GET /api/config echoes the 📁 group entry the picker
    # selected. None when the selection is a plain folder — every path
    # consumer (starter config, template, scan boundary) must go through
    # :meth:`primary_active_directory`, never read the group name.
    active_config_name: str | None = None
    config_path: Path | None = None
    # True while the active config is an in-memory trial from a
    # dropped/loaded content payload (no disk anchor).
    session_trial: bool = False
    # Raw YAML text behind ``session_trial`` trials (issue #97): the ONLY
    # record of what was applied, since parsing discards the payload.
    # GET /content echoes it so a reopened editor shows the live trial
    # configuration. Cleared by every disk-anchoring path — it belongs to
    # no real file, so anchoring invalidates it.
    trial_content: str | None = None
    # Shared secret verifying handoff requests from a second ProFiles
    # launch (issue #4); None disables the identity/handoff endpoints.
    instance_token: str | None = None
    cached_results: list[Any] = field(default_factory=list)
    scan_in_progress: bool = False
    scan_generation: int = 0
    # Candidates found so far by the running scan; surfaced live through
    # the /api/scan/events SSE payload (issue #152). Server-global by the
    # existing single-active-scan state model (see the #152 design spec).
    scan_progress_count: int = 0
    # Watch-mode runtime (issue #223; per-root set #255): one directory-
    # mtime probe per EXISTING root of the committed selection, plus its
    # bookkeeping. The set models "one watcher per existing root of the
    # selection" — a group watches all its live folders, a single-root
    # selection watches its one root (started even when missing: it errors
    # on its own first walk). ``watch_seq`` counts debounced change
    # notifications across the whole set; the watcher threads and route
    # handlers both mutate the watch fields under ``_watch_lock`` (cheap
    # counter bumps and list swaps only — the watcher-thread callback
    # contract). ``watch_recursive`` records the recursion intent of the
    # last scan/enable so a re-enable mirrors the same boundary.
    watchers: list[DirectoryWatcher] = field(default_factory=list)
    watch_seq: int = 0
    watch_error: str | None = None
    watch_recursive: bool = True
    # Depth picked by the last scan (#240); None = no pick (enable keeps
    # the config-chain boundary until the next scan re-targets).
    watch_max_depth: int | None = None
    _watch_lock: threading.Lock = field(default_factory=threading.Lock, repr=False)
    # Operator lock for the start/stop/retarget lifecycle (final review,
    # #223): serializes the whole enable/disable/re-target body — including
    # the poller-thread join — so ``_watch_lock`` stays a cheap counter/
    # state lock and is NEVER held across a join (a watcher callback
    # needing it mid-join would otherwise deadlock until the join timeout).
    # Public name: routes are the designated operators, same as for the
    # underscore-prefixed state lock.
    watch_ops_lock: threading.Lock = field(default_factory=threading.Lock, repr=False)
    # UI events recorded by external actors (config handoff), drained by
    # the frontend's /api/notifications poll.
    _external_events: list[dict[str, Any]] = field(default_factory=list)
    _external_event_seq: int = 0

    def active_config_path(self) -> Path:
        """Return the configuration file this server considers active.

        Resolution order mirrors launch-time resolution: any explicit
        ``config_path`` recorded after loading, then the path carried by
        the loaded :class:`AppConfig`, then a core search of the CWD
        subtree, and finally :func:`default_config_path` (the per-user
        ``~/.profiles/.profiles`` for launcher-style launches, the
        project folder otherwise; issue #191). An existing **directory**
        is never returned as the config file — the ``CWD == home``
        collision with the ``~/.profiles`` log directory falls through to
        :func:`default_config_path` instead.
        """
        config_path = self.config_path or getattr(self.config, "config_path", None)
        if config_path is None:
            config_path = find_config_file() or default_config_path()
        resolved = Path(config_path)
        try:
            if resolved.is_dir():
                return default_config_path()
        except OSError:
            pass
        return resolved

    def primary_active_directory(self) -> Path | None:
        """Return the filesystem directory path consumers should act on (#255).

        When the committed selection is a config group
        (``active_config_name`` set), the answer is the group's first
        **existing** scan root — resolved through
        :func:`~profiles.core.config.service.resolve_selection` over the
        named config's scan list and, when it offers no existing root,
        falling through the remaining configs' scan lists in order — so a
        group name can never leak into a starter config, a rendered
        template, or the scan boundary. Otherwise it is the plain
        :attr:`active_directory`.

        Returns ``None`` when no existing scan root is available (callers
        apply their own fallback, e.g. :func:`default_search_directory`).
        """
        if not self.active_config_name:
            return self.active_directory
        resolution = resolve_selection(self.config, self.active_config_name)
        if resolution is not None and resolution.primary:
            return Path(resolution.primary)
        for machine in self.config.configurations:
            for scan_dir in machine.scan:
                if scan_dir and Path(scan_dir).expanduser().is_dir():
                    return Path(scan_dir)
        return None

    def scan_roots(self) -> list[Path]:
        """Return every filesystem root the current selection covers (#262).

        Read-only twin of the commit policy's tail (the scan route's
        ``_resolve_scan_roots``): the committed config group's resolved
        roots when the selection is a group (``active_config_name`` set),
        the plain :attr:`active_directory` otherwise. Empty when nothing
        is selected. Launch/workflow containment checks use this to keep
        client-supplied absolute paths inside the scanned tree.
        """
        if self.active_config_name:
            resolution = resolve_selection(self.config, self.active_config_name)
            if resolution is not None:
                return [Path(p) for p in resolution.roots]
        return [self.active_directory] if self.active_directory else []

    def record_external_event(
        self, kind: str, message: str, *, config_applied: bool = False
    ) -> int:
        """Buffer a UI notification for the polling channel; return its id.

        The buffer is capped so a long-lived server cannot grow it
        without bound even when no client is polling.

        Every event is also mirrored to the logger as a DEBUG TOAST
        record (issue #194): the single choke point covers all current
        and future producers (odoc applier, instance handoff route).
        """
        self._external_event_seq += 1
        self._external_events.append(
            {
                "id": self._external_event_seq,
                "kind": kind,
                "message": message,
                "config_applied": config_applied,
            }
        )
        if len(self._external_events) > _MAX_EXTERNAL_EVENTS:
            excess = len(self._external_events) - _MAX_EXTERNAL_EVENTS
            del self._external_events[:excess]
        events.toast(
            _LOGGER,
            source="server",
            kind=kind,
            message=message,
            applied=config_applied,
        )
        return self._external_event_seq

    def external_events_after(self, after_id: int) -> list[dict[str, Any]]:
        """Return buffered events with an id greater than *after_id*."""
        return [event for event in self._external_events if event["id"] > after_id]
