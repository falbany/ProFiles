"""Tests for POST /api/config/reload — re-read the attached config from disk."""

from __future__ import annotations

import logging
from pathlib import Path

import pytest
from httpx import ASGITransport, AsyncClient

from profiles.core.config.models import AppConfig
from profiles.server.app import create_app
from profiles.server.state import ServerState


@pytest.fixture
def config_state(tmp_path: Path) -> ServerState:
    config = AppConfig(
        title="Stale In-Memory",
        search_dir=str(tmp_path),
        extensions=(".old",),
    )
    config.config_path = tmp_path / ".profiles"
    return ServerState(config=config, active_directory=tmp_path)


@pytest.mark.anyio
async def test_reload_rereads_file_from_disk(config_state: ServerState, tmp_path: Path) -> None:
    config_path = tmp_path / ".profiles"
    config_path.write_text(
        "version: 1\ndefaults:\n  title: Fresh From Disk\n  extensions: ['.newext']\n",
        encoding="utf-8",
    )
    config_state.config.config_path = config_path
    config_state.config_path = config_path

    app = create_app(config_state)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post("/api/config/reload")

    assert response.status_code == 200
    payload = response.json()
    assert payload["reloaded"] is True
    assert payload["title"] == "Fresh From Disk"
    assert ".newext" in payload["extensions"]
    assert ".old" not in payload["extensions"]
    assert config_state.config.title == "Fresh From Disk"


@pytest.mark.anyio
async def test_reload_reruns_directory_resolution(
    config_state: ServerState, tmp_path: Path
) -> None:
    config_dir = tmp_path / "config-dir"
    config_dir.mkdir()
    scan_dir = tmp_path / "machine-scan"
    scan_dir.mkdir()
    config_path = config_dir / ".profiles"
    config_path.write_text(
        "version: 1\n"
        "configs:\n"
        "  machine:\n"
        "    match:\n"
        "      hostname: ['*']\n"
        "    scan: ['" + str(scan_dir) + "']\n",
        encoding="utf-8",
    )
    config_state.config.config_path = config_path
    config_state.config_path = config_path

    app = create_app(config_state)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post("/api/config/reload")

    assert response.status_code == 200
    assert response.json()["active_directory"] == str(scan_dir)


@pytest.mark.anyio
async def test_reload_missing_file_returns_404_and_keeps_config(
    config_state: ServerState, tmp_path: Path
) -> None:
    missing = tmp_path / "gone.profiles"
    config_state.config.config_path = missing
    config_state.config_path = missing
    original = config_state.config

    app = create_app(config_state)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post("/api/config/reload")

    assert response.status_code == 404
    assert "not found" in response.json()["detail"].lower()
    # The in-memory config is kept — no silent wipe to defaults.
    assert config_state.config is original


@pytest.mark.anyio
async def test_reload_invalid_file_returns_400_and_keeps_config(
    config_state: ServerState, tmp_path: Path
) -> None:
    config_path = tmp_path / ".profiles"
    config_path.write_text("defaults: [unclosed", encoding="utf-8")
    config_state.config.config_path = config_path
    config_state.config_path = config_path
    original = config_state.config

    app = create_app(config_state)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post("/api/config/reload")

    assert response.status_code == 400
    assert "detail" in response.json()
    assert config_state.config is original


@pytest.mark.anyio
async def test_reload_reports_theme_change(config_state: ServerState, tmp_path: Path) -> None:
    config_path = tmp_path / ".profiles"
    config_path.write_text(
        "version: 1\ndefaults:\n  theme: 'light'\n",
        encoding="utf-8",
    )
    config_state.config.config_path = config_path
    config_state.config_path = config_path

    app = create_app(config_state)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post("/api/config/reload")

    assert response.status_code == 200
    assert response.json()["theme"] == "light"


# ---------------------------------------------------------------------------
# Telemetry wiring (issue #268 §7): the reload endpoint emits
# config_reloaded on success and config_reload_failed on both failure paths.
# ---------------------------------------------------------------------------


def _event_records(caplog: pytest.LogCaptureFixture, event: str) -> list[logging.LogRecord]:
    """Caplog records whose formatted message carries *event*."""
    return [r for r in caplog.records if event in r.message]


@pytest.mark.anyio
async def test_reload_success_emits_config_reloaded(
    config_state: ServerState, tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    """A successful reload logs CONFIG_RELOADED carrying the config path (INFO)."""
    config_path = tmp_path / ".profiles"
    config_path.write_text("version: 1\n", encoding="utf-8")
    config_state.config.config_path = config_path
    config_state.config_path = config_path

    app = create_app(config_state)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        with caplog.at_level(logging.DEBUG, logger="profiles"):
            await client.post("/api/config/reload")

    records = _event_records(caplog, "CONFIG_RELOADED")
    assert len(records) == 1
    assert f"path={config_path}" in records[0].message
    assert records[0].levelno == logging.INFO
    assert not _event_records(caplog, "CONFIG_RELOAD_FAILED")


@pytest.mark.anyio
async def test_reload_missing_file_emits_config_reload_failed(
    config_state: ServerState, tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    """The missing-path branch logs CONFIG_RELOAD_FAILED (ERROR) before 404."""
    missing = tmp_path / "gone.profiles"
    config_state.config.config_path = missing
    config_state.config_path = missing

    app = create_app(config_state)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        with caplog.at_level(logging.DEBUG, logger="profiles"):
            response = await client.post("/api/config/reload")

    assert response.status_code == 404
    records = _event_records(caplog, "CONFIG_RELOAD_FAILED")
    assert len(records) == 1
    assert f"path={missing}" in records[0].message
    assert 'error="config file not found"' in records[0].message
    assert records[0].levelno == logging.ERROR
    assert not _event_records(caplog, "CONFIG_RELOADED")


@pytest.mark.anyio
async def test_reload_invalid_file_emits_config_reload_failed(
    config_state: ServerState, tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    """The ValueError→400 branch logs CONFIG_RELOAD_FAILED before raising."""
    config_path = tmp_path / ".profiles"
    config_path.write_text("defaults: [unclosed", encoding="utf-8")
    config_state.config.config_path = config_path
    config_state.config_path = config_path

    app = create_app(config_state)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        with caplog.at_level(logging.DEBUG, logger="profiles"):
            response = await client.post("/api/config/reload")

    assert response.status_code == 400
    records = _event_records(caplog, "CONFIG_RELOAD_FAILED")
    assert len(records) == 1
    assert f"path={config_path}" in records[0].message
    assert "\n" not in records[0].message
    assert "\r" not in records[0].message
    error_field = [part for part in records[0].message.split() if part.startswith("error=")]
    assert error_field and error_field[0] != 'error=""'
    assert records[0].levelno == logging.ERROR
    assert not _event_records(caplog, "CONFIG_RELOADED")


@pytest.mark.anyio
async def test_reload_non_utf8_file_returns_422_and_keeps_config(
    config_state: ServerState, tmp_path: Path
) -> None:
    config_path = tmp_path / ".profiles"
    config_path.write_bytes(b"defaults:\n  title: \xff\xfe\n")
    config_state.config.config_path = config_path
    config_state.config_path = config_path
    original = config_state.config

    app = create_app(config_state)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post("/api/config/reload")

    assert response.status_code == 422
    assert "utf-8" in response.json()["detail"].lower()
    assert config_state.config is original
