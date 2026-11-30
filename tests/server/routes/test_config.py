"""Test config and filesystem routes."""

from __future__ import annotations

from pathlib import Path

import pytest
from httpx import ASGITransport, AsyncClient

from profiles.core.config.models import AppConfig, MachineConfiguration, MatchCriteria
from profiles.core.config.reader import ConfigReader
from profiles.server.app import create_app
from profiles.server.routes.config import _config_response
from profiles.server.state import ServerState


@pytest.fixture
def test_state(tmp_path: Path) -> ServerState:
    test_dir = tmp_path / "programs"
    test_dir.mkdir()
    (test_dir / "prog.mttl").write_text("dummy")
    config = AppConfig(
        title="Test Bench",
        search_dir=str(test_dir),
        extensions=(".mttl",),
    )
    return ServerState(config=config, active_directory=test_dir)


@pytest.mark.anyio
async def test_get_config(test_state: ServerState) -> None:
    app = create_app(test_state)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get("/api/config")
        assert response.status_code == 200
        data = response.json()
        assert data["title"] == "Test Bench"
        assert len(data["directories"]) == 1
        assert str(test_state.active_directory) == data["active_directory"]


@pytest.mark.anyio
async def test_get_config_uses_presets_for_selected_scan_directory(test_state: ServerState) -> None:
    test_state.config.configurations = [
        MachineConfiguration(
            name="production",
            scan=(str(test_state.active_directory),),
            extensions=("mttl OR mttx", "mttl"),
            filters=("", "tmp", "prod"),
        )
    ]
    app = create_app(test_state)

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get("/api/config")

    assert response.status_code == 200
    data = response.json()
    assert data["extensions"] == ["mttl OR mttx", "mttl", ".mttl"]
    assert data["filters"] == ["", "tmp", "prod", "PROD", "DEV"]


@pytest.mark.anyio
async def test_config_payload_exposes_resolved_depth(test_state: ServerState) -> None:
    """GET /api/config exposes the resolved scan depth (#240).

    Given: a config whose defaults set ``max_search_depth = 7``
    When: the config payload is built
    Then: ``max_search_depth`` is 7 and the removed ``recursive_search``
        key is absent from the payload
    """
    test_state.config.max_search_depth = 7
    app = create_app(test_state)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get("/api/config")

    assert response.status_code == 200
    body = response.json()
    assert body["max_search_depth"] == 7
    assert "recursive_search" not in body


@pytest.mark.anyio
async def test_config_payload_per_station_depth(test_state: ServerState) -> None:
    """A matching machine entry's depth overrides the config defaults (#240).

    Given: defaults ``max_search_depth = 7`` and a machine configuration
        matching the active directory with ``max_search_depth = 4``
    When: the config payload is built for that directory
    Then: the per-station depth (4) wins
    """
    test_state.config.max_search_depth = 7
    test_state.config.configurations = [
        MachineConfiguration(
            name="depth-station",
            scan=(str(test_state.active_directory),),
            max_search_depth=4,
        )
    ]
    app = create_app(test_state)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get("/api/config")

    assert response.status_code == 200
    assert response.json()["max_search_depth"] == 4


@pytest.mark.anyio
async def test_select_directory(test_state: ServerState, tmp_path: Path) -> None:
    new_dir = tmp_path / "new_programs"
    new_dir.mkdir()
    app = create_app(test_state)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post(
            "/api/config/select-directory",
            json={"directory": str(new_dir)},
        )
        assert response.status_code == 200
        data = response.json()
        assert data["active_directory"] == str(new_dir)
        assert test_state.active_directory == new_dir


@pytest.mark.anyio
async def test_select_directory_returns_its_configuration_presets(
    test_state: ServerState, tmp_path: Path
) -> None:
    new_dir = tmp_path / "new_programs"
    new_dir.mkdir()
    test_state.config.configurations = [
        MachineConfiguration(
            name="new-programs",
            scan=(str(new_dir),),
            extensions=("exe",),
            filters=("installer",),
        )
    ]
    app = create_app(test_state)

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post(
            "/api/config/select-directory",
            json={"directory": str(new_dir)},
        )

    assert response.status_code == 200
    data = response.json()
    assert data["extensions"][0] == "exe"
    assert data["filters"][0] == "installer"


@pytest.mark.anyio
async def test_select_directory_keeps_symlink_form_of_user_path(
    test_state: ServerState, tmp_path: Path
) -> None:
    """The picked directory is stored as sent, not canonicalized.

    resolve() rewrites Windows mapped network drives (M:/...) to their UNC
    target; the active directory must keep the user's drive-letter form.
    A symlink stands in for that transformation on every platform.
    """
    real_dir = tmp_path / "real_programs"
    real_dir.mkdir()
    link = tmp_path / "link_programs"
    link.symlink_to(real_dir, target_is_directory=True)
    app = create_app(test_state)

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post(
            "/api/config/select-directory",
            json={"directory": str(link)},
        )

    assert response.status_code == 200
    assert response.json()["active_directory"] == str(link)
    assert test_state.active_directory == link


@pytest.mark.anyio
async def test_fs_browse(test_state: ServerState, tmp_path: Path) -> None:
    app = create_app(test_state)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get(f"/api/fs/browse?path={tmp_path}")
        assert response.status_code == 200
        data = response.json()
        assert "items" in data
        assert any(item["name"] == "programs" and item["is_dir"] for item in data["items"])


# ---------------------------------------------------------------------------
# Per-user config path policy (issue #191)
# ---------------------------------------------------------------------------


class TestActiveConfigPathPolicy:
    """ServerState.active_config_path fallback rules from issue #191."""

    def test_never_returns_an_existing_directory(self, test_state, tmp_path: Path) -> None:
        """A directory (the ~/.profiles log-dir collision) is never the config."""
        collision = tmp_path / ".profiles"
        collision.mkdir()  # a DIRECTORY named like a config
        test_state.config_path = collision
        assert test_state.active_config_path() != collision
        assert not test_state.active_config_path().is_dir()

    def test_falls_back_to_default_config_path_when_unanchored(
        self, test_state, tmp_path: Path, isolated_user_home, monkeypatch
    ) -> None:
        """No recorded path → default_config_path (CWD-aware, issue #191).

        An informative empty CWD proposes in place; a System32-style CWD
        proposes the per-user ``~/.profiles/.profiles``.
        """
        test_state.config_path = None
        test_state.config.config_path = None

        empty_cwd = tmp_path / "empty-cwd"
        empty_cwd.mkdir()
        monkeypatch.chdir(empty_cwd)
        assert test_state.active_config_path() == empty_cwd / ".profiles"

        monkeypatch.setenv("SystemRoot", str(tmp_path))
        system32 = tmp_path / "System32"
        system32.mkdir()
        monkeypatch.chdir(system32)
        assert test_state.active_config_path() == (isolated_user_home / ".profiles" / ".profiles")

    def test_recorded_file_path_is_returned_as_is(self, test_state, tmp_path: Path) -> None:
        anchored = tmp_path / "sub" / ".profiles"
        anchored.parent.mkdir()
        anchored.write_text("version: 1\n", encoding="utf-8")
        test_state.config_path = anchored
        assert test_state.active_config_path() == anchored


@pytest.mark.anyio
async def test_get_config_prefills_home_for_uninformative_cwd(
    tmp_path: Path, isolated_user_home, monkeypatch
) -> None:
    """Empty-config first paint never scans System32 (issue #191).

    Given: a defaults-only config with NO candidate directories at all
    When: GET /api/config runs with a %SystemRoot%\\System32-style CWD
    Then: the active-directory fallback is the (isolated) home folder
    """
    config = AppConfig(title="Fresh Install", search_dir="", extensions=(".mttl",))
    config.config_path = tmp_path / "nowhere" / ".profiles"
    state = ServerState(config=config, active_directory=None)

    monkeypatch.setenv("SystemRoot", str(tmp_path))
    system32 = tmp_path / "System32"
    system32.mkdir()
    monkeypatch.chdir(system32)

    app = create_app(state)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get("/api/config")

    assert response.status_code == 200
    assert response.json()["active_directory"] == str(isolated_user_home)


# ---------------------------------------------------------------------------
# Multi-folder startup: group selection echo + primary path (issue #255)
# ---------------------------------------------------------------------------


def _write_multi_folder_config(config_file: Path, scan_dirs: list[Path]) -> None:
    """Write a .profiles whose hostname-matched ``prod`` config scans *scan_dirs*."""
    scan_lines = "\n".join(f"            - {directory}" for directory in scan_dirs)
    config_file.write_text(
        "version: 1\n"
        "defaults:\n"
        "    extensions: ['.mttl']\n"
        "configs:\n"
        "    prod:\n"
        "        match:\n"
        "            hostname: ['*']\n"
        "        scan:\n"
        f"{scan_lines}\n",
        encoding="utf-8",
    )


def test_config_response_group_startup(tmp_path: Path, isolated_user_home) -> None:
    """A multi-folder hostname-matched config starts on the group entry (#255).

    Given: a .profiles whose ``prod`` config (hostname ``*``) scans two
        folders, only the first of which exists on disk
    When: the config response is built for a fresh state (no selection)
    Then: the echo is the committed group NAME, the filesystem path is the
        group's primary (first existing) scan root, and the group shows up
        as a 📁 directory entry while the back-compat ``directories`` key
        keeps its path-list shape
    """
    dir_a = tmp_path / "dir_a"
    dir_a.mkdir()
    dir_b = tmp_path / "dir_b"  # intentionally absent from disk

    config_file = tmp_path / ".profiles"
    _write_multi_folder_config(config_file, [dir_a, dir_b])
    state = ServerState(config=ConfigReader(config_file).load(), active_directory=None)

    body = _config_response(state)

    assert body["active_directory"] == "prod"
    assert body["active_directory_path"] == str(dir_a)
    entries = {entry["label"]: entry for entry in body["directory_entries"]}
    assert entries["prod"]["icon"] == "📁"
    assert entries["prod"]["paths"] == [str(dir_a), str(dir_b)]
    assert entries[str(dir_a)]["icon"] == "📄"
    assert "directories" in body  # back-compat key survives
    assert body["directories"] == [str(dir_a), str(dir_b)]


def test_config_response_single_folder_startup_unchanged(
    tmp_path: Path, isolated_user_home
) -> None:
    """A single-folder config starts on its path; echo stays the path (#255).

    Given: a hostname-matched machine config with exactly one scan folder
    When: the config response is built for a fresh state (no selection)
    Then: both the echo and the filesystem path are that folder, and no 📁
        group entry is emitted
    """
    dir_a = tmp_path / "dir_a"
    dir_a.mkdir()
    config = AppConfig(title="Solo Bench", extensions=(".mttl",))
    config.configurations = [
        MachineConfiguration(
            name="solo",
            match=MatchCriteria(hostname=("*",)),
            scan=(str(dir_a),),
        )
    ]
    state = ServerState(config=config, active_directory=None)

    body = _config_response(state)

    assert body["active_directory"] == str(dir_a)
    assert body["active_directory_path"] == str(dir_a)
    assert [entry["icon"] for entry in body["directory_entries"]] == ["📄"]
    assert body["directory_entries"][0]["label"] == str(dir_a)


@pytest.mark.anyio
async def test_create_with_group_selected_writes_primary_path(
    tmp_path: Path, isolated_user_home
) -> None:
    """POST /api/config/create with a group active writes a real search_dir (#255).

    Given: a session whose committed selection is the ``prod`` group (two
        scan roots, only the first existing)
    When: a starter config is created in a fresh directory
    Then: the written ``search_dir`` is the group's primary root — never
        the group name
    """
    dir_a = tmp_path / "dir_a"
    dir_a.mkdir()
    dir_b = tmp_path / "dir_b"  # intentionally absent from disk
    config = AppConfig(title="Group Bench", extensions=(".mttl",))
    config.configurations = [
        MachineConfiguration(
            name="prod",
            match=MatchCriteria(hostname=("*",)),
            scan=(str(dir_a), str(dir_b)),
        )
    ]
    state = ServerState(
        config=config,
        active_directory=dir_a,
        active_config_name="prod",
    )

    create_target = tmp_path / "fresh"
    app = create_app(state)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post(
            "/api/config/create",
            json={"directory": str(create_target)},
        )

    assert response.status_code == 200
    written = create_target / ".profiles"
    assert written.exists()
    starter = ConfigReader(written).load()
    assert starter.search_dir == str(dir_a)
    assert starter.search_dir != "prod"


# ---------------------------------------------------------------------------
# select-directory accepts config names (issue #255)
# ---------------------------------------------------------------------------


@pytest.mark.anyio
async def test_select_directory_by_group_name(test_state: ServerState, tmp_path: Path) -> None:
    """Posting the config name selects the group: echo = name, path = primary.

    Given: a ``prod`` machine config scanning two folders, only the first
        of which exists on disk
    When: ``POST /api/config/select-directory`` is sent the NAME ``prod``
    Then: the response echoes the committed group name, and the state
        commits the name with the group's primary (first existing) scan
        root as the filesystem path
    """
    dir_a = tmp_path / "dir_a"
    dir_a.mkdir()
    dir_b = tmp_path / "dir_b"  # intentionally absent: primary is dir_a
    test_state.config.configurations = [
        MachineConfiguration(
            name="prod",
            match=MatchCriteria(hostname=("*",)),
            scan=(str(dir_a), str(dir_b)),
        )
    ]
    app = create_app(test_state)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post("/api/config/select-directory", json={"directory": "prod"})

    assert response.status_code == 200
    body = response.json()
    assert body["active_directory"] == "prod"
    assert body["active_directory_path"] == str(dir_a)
    assert test_state.active_config_name == "prod"
    assert test_state.active_directory == dir_a


@pytest.mark.anyio
async def test_select_directory_group_name_case_insensitive(
    test_state: ServerState, tmp_path: Path
) -> None:
    """The name match is case-insensitive: ``PROD`` selects ``prod`` (#255).

    Given: a machine config named ``prod`` scanning two existing folders
    When: the selection is posted as ``PROD``
    Then: the request succeeds and echoes the config's canonical name
    """
    dir_a = tmp_path / "dir_a"
    dir_a.mkdir()
    dir_b = tmp_path / "dir_b"
    dir_b.mkdir()
    test_state.config.configurations = [
        MachineConfiguration(
            name="prod",
            match=MatchCriteria(hostname=("*",)),
            scan=(str(dir_a), str(dir_b)),
        )
    ]
    app = create_app(test_state)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post("/api/config/select-directory", json={"directory": "PROD"})

    assert response.status_code == 200
    assert response.json()["active_directory"] == "prod"


@pytest.mark.anyio
async def test_select_directory_single_folder_name_lands_on_path(
    test_state: ServerState, tmp_path: Path
) -> None:
    """A single-folder config name resolves to its scan path (#255).

    Given: a machine config named ``solo`` scanning exactly one folder
    When: the selection is posted as ``solo``
    Then: the response echoes the PATH (never a group) and the state
        commits that folder as a plain directory selection
    """
    only_root = tmp_path / "solo_root"
    only_root.mkdir()
    test_state.config.configurations = [
        MachineConfiguration(
            name="solo",
            match=MatchCriteria(hostname=("*",)),
            scan=(str(only_root),),
        )
    ]
    app = create_app(test_state)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post("/api/config/select-directory", json={"directory": "solo"})

    assert response.status_code == 200
    body = response.json()
    assert body["active_directory"] == str(only_root)
    assert test_state.active_directory == only_root
    assert test_state.active_config_name is None


@pytest.mark.anyio
async def test_select_directory_unknown_name_still_400s(test_state: ServerState) -> None:
    """An unknown name that is not an existing path is refused as today.

    Given: a value matching no config name and no directory on disk
    When: the selection is posted
    Then: the historical 400 with the exact legacy message is returned
    """
    app = create_app(test_state)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post("/api/config/select-directory", json={"directory": "nope"})

    assert response.status_code == 400
    assert response.json()["detail"] == "Directory does not exist"


@pytest.mark.anyio
async def test_select_directory_group_with_no_existing_root_400s(
    test_state: ServerState, tmp_path: Path
) -> None:
    """A group whose scan roots exist nowhere is refused, never committed (#255).

    Given: a machine config named ``ghost`` scanning two folders, neither
        of which exists on disk
    When: the selection is posted as ``ghost``
    Then: the historical 400 with the exact legacy message is returned and
        the previous selection is left untouched
    """
    ghost_a = tmp_path / "ghost_a"  # intentionally absent from disk
    ghost_b = tmp_path / "ghost_b"  # intentionally absent from disk
    test_state.config.configurations = [
        MachineConfiguration(
            name="ghost",
            match=MatchCriteria(hostname=("*",)),
            scan=(str(ghost_a), str(ghost_b)),
        )
    ]
    app = create_app(test_state)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post("/api/config/select-directory", json={"directory": "ghost"})

    assert response.status_code == 400
    assert response.json()["detail"] == "Directory does not exist"
    assert test_state.active_config_name is None
    assert test_state.active_directory == tmp_path / "programs"
