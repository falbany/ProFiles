"""Log viewer endpoints for inspecting the rotating ``profiles.log``."""

from __future__ import annotations

import logging
from typing import Literal

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field

from profiles.core.telemetry import events, log_viewer
from profiles.core.telemetry.diagnostics import default_log_path

router = APIRouter(prefix="/api/logs", tags=["logs"])

# Server-side telemetry logger (the "profiles" logger writes profiles.log);
# same module-level lookup as server/app.py.
_LOGGER = logging.getLogger("profiles")

# Matches the default used by ProFileApp; overridable per request.
_DEFAULT_LOG_PATH = default_log_path()

# Frontend toasts are one-liners by construction; the cap keeps a stray or
# hostile client (the server can be LAN-exposed) from flooding profiles.log.
_MAX_CLIENT_MESSAGE_LENGTH = 500


class ClientLogRequest(BaseModel):
    """Body of ``POST /api/logs/client`` — a frontend toast mirror (issue #194)."""

    message: str = Field(min_length=1, max_length=_MAX_CLIENT_MESSAGE_LENGTH)
    kind: Literal["info", "error"] = "info"


@router.get("")
def get_logs(
    limit: int = Query(default=500, ge=1, le=5000),
    level: str | None = Query(default=None),
    search: str = Query(default=""),
    since_bytes: int = Query(default=0, ge=0),
) -> dict:
    """Return the tail of the log file as structured entries.

    Deliberately a **sync** handler (issue #268 audit): the tail read +
    parse is blocking file I/O, so FastAPI runs it in the threadpool
    instead of stalling the event loop under the viewer's 2 s live-tail
    polls.

    Args:
        limit: Maximum number of entries to return.
        level: Optional level name; entries at or above that severity are kept.
        search: Optional case-insensitive substring filter.
        since_bytes: Size the client last saw. When it matches the current
            file size, nothing has been written — the tail read and parse
            are skipped entirely and an empty ``entries`` list comes back
            with ``unchanged: true``. A rotation changes the size, so a
            same-size collision costs at most one poll cycle.

    Returns:
        A payload with ``path``, ``size_bytes``, ``unchanged``,
        ``total_returned`` and ``entries`` (oldest first). An empty entry
        list with ``unchanged: false`` means the log is absent or fully
        filtered out — both are valid, non-error states. ``raw`` carries
        the original line only for unparsed (torn) entries; parsed
        entries reconstruct it from the grammar client-side.
    """
    normalized_level = level.upper() if level else None
    if normalized_level and normalized_level not in log_viewer.LOG_LEVELS:
        raise HTTPException(
            status_code=400,
            detail=f"Unknown level '{level}'. Expected one of {list(log_viewer.LOG_LEVELS)}",
        )

    size = log_viewer.log_file_size(_DEFAULT_LOG_PATH)
    if since_bytes and size == since_bytes:
        # Incremental short-circuit (issue #268 audit): nothing was
        # written since the client's last look — skip the read+parse.
        return {
            "path": _DEFAULT_LOG_PATH,
            "size_bytes": size,
            "unchanged": True,
            "total_returned": 0,
            "entries": [],
        }

    entries = log_viewer.read_log_entries(
        _DEFAULT_LOG_PATH,
        limit=limit,
        level=normalized_level,
        search=search,
    )
    return {
        "path": _DEFAULT_LOG_PATH,
        "size_bytes": size,
        "unchanged": False,
        "total_returned": len(entries),
        "entries": [
            {
                "timestamp": entry.timestamp,
                "level": entry.level,
                "source": entry.source,
                "message": entry.message,
                "event": entry.event,
                # Parsed entries omit raw (a near-duplicate of the
                # structured fields); torn lines keep it verbatim.
                "raw": entry.raw if entry.level == log_viewer.UNKNOWN_LEVEL else "",
            }
            for entry in entries
        ],
    }


@router.post("/client")
async def post_client_log(payload: ClientLogRequest) -> dict:
    """Mirror a frontend toast into ``profiles.log`` at DEBUG (issue #194).

    Logging only, fire-and-forget from the client's perspective: failures
    here must never surface in the UI, and this endpoint must never buffer
    an external event (no toast feedback loop).
    """
    events.toast(_LOGGER, source="web", kind=payload.kind, message=payload.message)
    return {"status": "ok"}
