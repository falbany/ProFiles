"""Tests for file action endpoints used by the web context menu."""

from __future__ import annotations

import builtins
import logging
from pathlib import Path
from unittest.mock import patch

import pytest
from httpx import ASGITransport, AsyncClient

from profiles.core.actions import ActionResult, ActionStatus
from profiles.core.config.models import AppConfig, MachineConfiguration
from profiles.server.app import create_app
from profiles.server.state import ServerState


@pytest.fixture
def test_state() -> ServerState:
    return ServerState(config=AppConfig(title="Test Bench"))


@pytest.mark.anyio
async def test_open_config_uses_active_config_path(test_state: ServerState, tmp_path: Path) -> None:
    """The Config button must open the ACTIVE config file, not cwd/.profiles."""
    config_path = tmp_path / ".profiles.yaml"
    config_path.write_text("version: 1\n", encoding="utf-8")
    test_state.config_path = config_path
    test_state.config.config_path = config_path
    expected = ActionResult(status=ActionStatus.SUCCESS, message="opened", path=config_path)
    app = create_app(test_state)

    with patch(
        "profiles.server.routes.actions.actions.open_config_file", return_value=expected
    ) as open_mock:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.post("/api/actions/open-config")

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "success"
    assert open_mock.call_args.args[0] == config_path


@pytest.mark.anyio
async def test_open_config_falls_back_to_core_search_when_path_unknown(
    test_state: ServerState, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """With no recorded config path, the core search drives resolution."""
    test_state.config_path = None
    test_state.config.config_path = None
    config_path = tmp_path / ".profiles"
    config_path.write_text("version: 1\n", encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    expected = ActionResult(status=ActionStatus.SUCCESS, message="opened", path=config_path)
    app = create_app(test_state)

    with patch(
        "profiles.server.routes.actions.actions.open_config_file", return_value=expected
    ) as open_mock:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.post("/api/actions/open-config")

    assert response.status_code == 200
    assert open_mock.call_args.args[0] == config_path


@pytest.mark.anyio
async def test_reveal_selects_file_and_returns_action_result(
    test_state: ServerState, tmp_path: Path
) -> None:
    target = tmp_path / "sample.txt"
    target.write_text("sample")
    expected = ActionResult(status=ActionStatus.SUCCESS, message="Revealed", path=target)
    app = create_app(test_state)

    with patch(
        "profiles.server.routes.actions.actions.reveal_in_file_manager", return_value=expected
    ) as reveal:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.post("/api/actions/reveal", json={"file_path": str(target)})

    assert response.status_code == 200
    assert response.json() == {"status": "success", "message": "Revealed", "path": str(target)}
    reveal.assert_called_once_with(target, logger=logging.getLogger("profiles"))


@pytest.mark.anyio
async def test_reveal_keeps_symlink_form_of_user_path(
    test_state: ServerState, tmp_path: Path
) -> None:
    """User-supplied paths are not canonicalized through resolve().

    On Windows resolve() rewrites mapped network drives (M:/...) to their
    UNC target; the boundary must preserve the form the client sent.
    Symlinks stand in for that transformation on every platform.
    """
    real_dir = tmp_path / "real"
    real_dir.mkdir()
    real_file = real_dir / "sample.txt"
    real_file.write_text("sample")
    link = tmp_path / "link"
    link.symlink_to(real_dir, target_is_directory=True)
    expected = ActionResult(status=ActionStatus.SUCCESS, message="Revealed", path=real_file)
    app = create_app(test_state)

    with patch(
        "profiles.server.routes.actions.actions.reveal_in_file_manager", return_value=expected
    ) as reveal:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.post(
                "/api/actions/reveal", json={"file_path": str(link / "sample.txt")}
            )

    assert response.status_code == 200
    reveal.assert_called_once_with(link / "sample.txt", logger=logging.getLogger("profiles"))


@pytest.mark.anyio
async def test_reveal_returns_failure_instead_of_false_success(
    test_state: ServerState, tmp_path: Path
) -> None:
    target = tmp_path / "sample.txt"
    target.write_text("sample")
    expected = ActionResult(status=ActionStatus.FAILED, message="Explorer failed", path=target)
    app = create_app(test_state)

    with patch(
        "profiles.server.routes.actions.actions.reveal_in_file_manager", return_value=expected
    ):
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.post("/api/actions/reveal", json={"file_path": str(target)})

    assert response.status_code == 500
    assert response.json()["detail"] == "Explorer failed"


@pytest.mark.anyio
async def test_file_metadata_endpoint_returns_properties(
    test_state: ServerState, tmp_path: Path
) -> None:
    target = tmp_path / "sample.txt"
    target.write_text("sample")
    app = create_app(test_state)

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post("/api/actions/metadata", json={"file_path": str(target)})

    assert response.status_code == 200
    data = response.json()
    assert data["name"] == "sample.txt"
    assert data["path"] == str(target)
    assert data["size_bytes"] == 6
    assert "modified" in data
    assert "created" in data


@pytest.mark.anyio
async def test_launch_forwards_config_and_logger(test_state: ServerState, tmp_path: Path) -> None:
    target = tmp_path / "app.mttl"
    target.write_text("dummy")
    test_state.config.search_dir = str(tmp_path)
    expected = ActionResult(status=ActionStatus.SUCCESS, message="Launched", path=target)
    app = create_app(test_state)

    with patch(
        "profiles.server.routes.actions.actions.launch_selected_file", return_value=expected
    ) as launch_mock:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.post(
                "/api/actions/launch",
                json={"directory": str(tmp_path), "filename": "app.mttl", "release": "1.0"},
            )

    assert response.status_code == 200
    assert response.json() == {"status": "success", "message": "Launched", "path": str(target)}
    launch_mock.assert_called_once()
    kwargs = launch_mock.call_args.kwargs
    assert kwargs.get("config") is test_state.config
    assert "logger" in kwargs


@pytest.mark.anyio
async def test_launch_path_form_wins_and_derives_pair(
    test_state: ServerState, tmp_path: Path
) -> None:
    """The row's absolute path (#262) wins; directory/filename derive from it."""
    root = tmp_path / "root"
    root.mkdir()
    target = root / "app.mttl"
    target.write_text("dummy", encoding="utf-8")
    test_state.active_directory = root
    expected = ActionResult(status=ActionStatus.SUCCESS, message="Launched", path=target)
    app = create_app(test_state)

    with patch(
        "profiles.server.routes.actions.actions.launch_selected_file", return_value=expected
    ) as launch_mock:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.post(
                "/api/actions/launch",
                json={
                    "path": str(target),
                    "directory": "user_folders",  # group NAME — unusable, must be ignored
                    "filename": "rel/app.mttl",
                },
            )

    assert response.status_code == 200
    kwargs = launch_mock.call_args.kwargs
    assert kwargs["directory"] == str(root)  # derived from the path, not the echo
    assert kwargs["filename"] == "app.mttl"


@pytest.mark.anyio
async def test_launch_path_outside_scan_roots_rejected(
    test_state: ServerState, tmp_path: Path
) -> None:
    """A provided path must sit under the active selection's roots (#208 caveat)."""
    root = tmp_path / "root"
    root.mkdir()
    outside = tmp_path / "outside"
    outside.mkdir()
    target = outside / "evil.mttl"
    target.write_text("dummy", encoding="utf-8")
    test_state.active_directory = root
    app = create_app(test_state)

    with patch("profiles.server.routes.actions.actions.launch_selected_file") as launch_mock:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.post("/api/actions/launch", json={"path": str(target)})

    assert response.status_code == 400
    assert "outside the scanned directories" in response.json()["detail"]
    launch_mock.assert_not_called()


@pytest.mark.anyio
async def test_launch_path_in_secondary_group_root(test_state: ServerState, tmp_path: Path) -> None:
    """The #262 regression: a group's NON-primary root launches via the row path."""
    root_a = tmp_path / "a"
    root_a.mkdir()
    root_b = tmp_path / "b"
    root_b.mkdir()
    target = root_b / "tool.mttl"
    target.write_text("dummy", encoding="utf-8")
    test_state.config.configurations = [
        MachineConfiguration(name="user_folders", scan=[str(root_a), str(root_b)])
    ]
    test_state.active_config_name = "user_folders"
    test_state.active_directory = root_a  # primary root only
    expected = ActionResult(status=ActionStatus.SUCCESS, message="Launched", path=target)
    app = create_app(test_state)

    with patch(
        "profiles.server.routes.actions.actions.launch_selected_file", return_value=expected
    ) as launch_mock:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.post(
                "/api/actions/launch",
                json={"path": str(target), "directory": "user_folders"},
            )

    assert response.status_code == 200
    kwargs = launch_mock.call_args.kwargs
    assert kwargs["directory"] == str(root_b)  # the row's own root, not the primary
    assert kwargs["filename"] == "tool.mttl"


@pytest.mark.anyio
async def test_delete_endpoint_removes_file(test_state: ServerState, tmp_path: Path) -> None:
    target = tmp_path / "sample.txt"
    target.write_text("sample")
    app = create_app(test_state)

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post("/api/actions/delete", json={"file_path": str(target)})

    assert response.status_code == 200
    assert response.json()["status"] == "success"
    assert not target.exists()


@pytest.mark.anyio
async def test_export_csv_saves_content_and_reports_path(
    test_state: ServerState, tmp_path: Path
) -> None:
    """The export endpoint delegates to core and reports the written path."""
    expected = ActionResult(
        status=ActionStatus.SUCCESS,
        message=f"CSV exported to {tmp_path / 'out.csv'}",
        path=tmp_path / "out.csv",
    )
    app = create_app(test_state)

    with patch(
        "profiles.server.routes.actions.actions.save_csv_export", return_value=expected
    ) as save_mock:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.post(
                "/api/actions/export-csv",
                json={"content": "name,version\n", "filename": "profiles-export-x.csv"},
            )

    assert response.status_code == 200
    assert response.json() == {
        "status": "success",
        "message": f"CSV exported to {tmp_path / 'out.csv'}",
        "path": str(tmp_path / "out.csv"),
    }
    assert save_mock.call_args.args == ("name,version\n", "profiles-export-x.csv")


@pytest.mark.anyio
async def test_save_image_delegates_to_core_and_reports_path(test_state: ServerState) -> None:
    """The save-image endpoint decodes base64 and delegates to core (issue #31)."""
    import base64

    png = b"\x89PNG-fake"
    expected = ActionResult(
        status=ActionStatus.SUCCESS,
        message="Image saved to /Downloads/qr.png",
        path=Path("/Downloads/qr.png"),
    )
    app = create_app(test_state)

    with patch(
        "profiles.server.routes.actions.actions.save_image_export", return_value=expected
    ) as save_mock:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.post(
                "/api/actions/save-image",
                json={
                    "image_base64": "data:image/png;base64," + base64.b64encode(png).decode(),
                    "filename": "profiles-qr-1.png",
                },
            )

    assert response.status_code == 200
    assert response.json() == {
        "status": "success",
        "message": "Image saved to /Downloads/qr.png",
        "path": "/Downloads/qr.png",
    }
    assert save_mock.call_args.args == (png, "profiles-qr-1.png")


@pytest.mark.anyio
async def test_save_image_rejects_invalid_base64(test_state: ServerState) -> None:
    """A non-base64 payload is rejected with 400 before touching the disk."""
    app = create_app(test_state)

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post(
            "/api/actions/save-image",
            json={"image_base64": "!!!not-base64!!!", "filename": "x.png"},
        )

    assert response.status_code == 400
    assert "Invalid base64 image payload" in response.json()["detail"]


@pytest.mark.anyio
async def test_export_csv_reports_failure_without_raising(test_state: ServerState) -> None:
    """A core-level failure is surfaced as a failed status, not an HTTP error."""
    expected = ActionResult(
        status=ActionStatus.FAILED,
        message="Could not write CSV export:\n/x/out.csv (Permission denied)",
        path=Path("/x/out.csv"),
    )
    app = create_app(test_state)

    with patch("profiles.server.routes.actions.actions.save_csv_export", return_value=expected):
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.post(
                "/api/actions/export-csv",
                json={"content": "a,b\n", "filename": "out.csv"},
            )

    assert response.status_code == 200
    assert response.json()["status"] == "failed"


# ---------------------------------------------------------------------------
# Telemetry wiring (issue #268 §7): the hash and open-folder routes emit
# their designed events — hash_computed / external_opened.
# ---------------------------------------------------------------------------


def _event_records(caplog: pytest.LogCaptureFixture, event: str) -> list[logging.LogRecord]:
    """Caplog records whose formatted message carries *event*."""
    return [r for r in caplog.records if event in r.message]


@pytest.mark.anyio
async def test_hash_success_emits_hash_computed_ok(
    test_state: ServerState, tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    """The /hash route logs HASH_COMPUTED status="ok" with the measured duration."""
    target = tmp_path / "sample.mttl"
    target.write_text("hash me", encoding="utf-8")
    app = create_app(test_state)

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        with caplog.at_level(logging.DEBUG, logger="profiles"):
            response = await client.post(
                "/api/actions/hash", json={"file_path": str(target), "algorithm": "md5"}
            )

    assert response.status_code == 200
    records = _event_records(caplog, "HASH_COMPUTED")
    assert len(records) == 1
    message = records[0].message
    assert 'algorithm="md5"' in message
    assert f"path={target}" in message
    assert 'status="ok"' in message
    assert "duration_ms=" in message
    assert records[0].levelno == logging.INFO


@pytest.mark.anyio
async def test_hash_read_failure_emits_hash_computed_failed(
    test_state: ServerState, tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    """An OSError mid-hash logs HASH_COMPUTED status="failed" before the 500."""
    target = tmp_path / "sample.mttl"
    target.write_text("hash me", encoding="utf-8")
    real_open = builtins.open

    def failing_open(file: object, *args: object, **kwargs: object) -> object:
        if str(file) == str(target):
            raise OSError("disk unavailable")
        return real_open(file, *args, **kwargs)  # type: ignore[arg-type]

    app = create_app(test_state)

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        with (
            caplog.at_level(logging.DEBUG, logger="profiles"),
            patch("builtins.open", side_effect=failing_open),
        ):
            response = await client.post(
                "/api/actions/hash", json={"file_path": str(target), "algorithm": "md5"}
            )

    assert response.status_code == 500
    records = _event_records(caplog, "HASH_COMPUTED")
    assert len(records) == 1
    message = records[0].message
    assert 'algorithm="md5"' in message
    assert f"path={target}" in message
    assert 'status="failed"' in message
    assert 'error="disk unavailable"' in message
    assert records[0].levelno == logging.DEBUG


@pytest.mark.anyio
async def test_open_folder_success_emits_external_opened_ok(
    test_state: ServerState, tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    """The /open-folder route logs EXTERNAL_OPENED kind="folder" status="ok"."""
    folder = tmp_path / "folder"
    folder.mkdir()
    app = create_app(test_state)

    with patch("profiles.server.routes.actions.open_file_explorer", return_value=True):
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            with caplog.at_level(logging.DEBUG, logger="profiles"):
                response = await client.post(
                    "/api/actions/open-folder", json={"file_path": str(folder)}
                )

    assert response.status_code == 200
    assert response.json() == {"success": True}
    records = _event_records(caplog, "EXTERNAL_OPENED")
    assert len(records) == 1
    message = records[0].message
    assert 'kind="folder"' in message
    assert f"path={folder}" in message
    assert 'status="ok"' in message
    assert records[0].levelno == logging.DEBUG


@pytest.mark.anyio
async def test_open_folder_failure_emits_external_opened_failed(
    test_state: ServerState, tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    """A failed explorer open logs EXTERNAL_OPENED status="failed" with a reason."""
    folder = tmp_path / "folder"
    folder.mkdir()
    app = create_app(test_state)

    with patch("profiles.server.routes.actions.open_file_explorer", return_value=False):
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            with caplog.at_level(logging.DEBUG, logger="profiles"):
                response = await client.post(
                    "/api/actions/open-folder", json={"file_path": str(folder)}
                )

    assert response.status_code == 200
    assert response.json() == {"success": False}
    records = _event_records(caplog, "EXTERNAL_OPENED")
    assert len(records) == 1
    message = records[0].message
    assert 'kind="folder"' in message
    assert f"path={folder}" in message
    assert 'status="failed"' in message
    assert 'reason="file manager open failed"' in message
    assert records[0].levelno == logging.DEBUG
