"""Tests for ``log_viewer`` tail reads (issue #268 audit)."""

from __future__ import annotations

import logging
from pathlib import Path

import pytest

from profiles.core.telemetry import log_viewer


def test_tail_read_does_not_pollute_profiles_log(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    """Reading the tail writes nothing into the log being read (audit F2).

    The old tail diagnostic propagated to the ``profiles`` handlers, so a
    ``verbose=DEBUG`` session's log grew by one line per viewer poll —
    the viewer polluting the very file it displays.
    """
    big = tmp_path / "profiles.log"
    body = "".join(f"2026-12-01 10:00:{i:02d} - INFO  - HOST: EVENT n={i}\n" for i in range(50))
    big.write_text(body, encoding="utf-8")
    monkeypatch.setattr(log_viewer, "_TAIL_WINDOW_BYTES", 64)

    with caplog.at_level(logging.DEBUG, logger="profiles"):
        entries = log_viewer.read_log_entries(big)

    assert entries, "the tail window must still yield entries"
    assert caplog.text == ""


def test_tail_window_drops_the_partial_leading_line(tmp_path: Path) -> None:
    """A seek into the middle of a line discards that torn fragment."""
    lines = "".join(
        f"2026-12-01 10:00:{i:02d} - INFO  - HOST: EVENT payload-{i}\n" for i in range(40)
    )
    log = tmp_path / "profiles.log"
    log.write_text(lines, encoding="utf-8")
    # Shrink the window so the seek lands inside some line's payload.
    monkeypatch_tail = 97
    original = log_viewer._TAIL_WINDOW_BYTES
    log_viewer._TAIL_WINDOW_BYTES = monkeypatch_tail
    try:
        entries = log_viewer.read_log_entries(log)
    finally:
        log_viewer._TAIL_WINDOW_BYTES = original

    # Every surviving entry parses cleanly — no torn fragment survived.
    assert entries
    assert all(e.level != "UNKNOWN" for e in entries)
    assert entries[-1].message.endswith("payload-39")
