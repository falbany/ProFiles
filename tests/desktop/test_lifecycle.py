"""Test desktop port discovery and background server lifecycle."""

from __future__ import annotations

import logging
import socket
import time
from pathlib import Path

import httpx
import pytest

from profiles.core.config.models import AppConfig, MachineConfiguration, MatchCriteria
from profiles.desktop.lifecycle import (
    BackgroundServer,
    ServerStartError,
    find_available_port,
)


def test_find_available_port() -> None:
    port = find_available_port(start_port=8088)
    assert 1024 <= port <= 65535


def test_find_available_port_skips_occupied_listener() -> None:
    """A port already held by another listener must never be returned."""
    blocker = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    blocker.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    blocker.bind(("127.0.0.1", 0))
    blocker.listen(1)
    occupied = blocker.getsockname()[1]
    try:
        assert find_available_port(start_port=occupied, max_attempts=1) != occupied
    finally:
        blocker.close()


def test_start_raises_when_port_is_taken() -> None:
    """A bind failure must surface instead of leaving a silently dead server."""
    blocker = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    blocker.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    blocker.bind(("127.0.0.1", 0))
    blocker.listen(1)
    taken_port = blocker.getsockname()[1]
    try:
        server = BackgroundServer(config=AppConfig(title="taken"), port=taken_port)
        with pytest.raises(ServerStartError) as excinfo:
            server.start()
        assert str(taken_port) in str(excinfo.value)
        assert not server.is_running
    finally:
        blocker.close()


def test_start_raises_against_running_profiles_instance() -> None:
    """A second launch must fail to bind a port held by a live ProFiles instance.

    Regression test for the issue #4 handoff: on Windows, setting
    ``SO_REUSEADDR`` on *both* listeners allowed the second launch to
    double-bind silently, so ``ServerStartError`` never fired and the
    config handoff to the running instance was never attempted.
    """
    first = BackgroundServer(config=AppConfig(title="owner"), port=0)
    first.start()
    try:
        second = BackgroundServer(config=AppConfig(title="second"), port=first.port)
        with pytest.raises(ServerStartError) as excinfo:
            second.start()
        assert str(first.port) in str(excinfo.value)
        assert not second.is_running
    finally:
        first.stop()


def test_stop_is_safe_before_start() -> None:
    server = BackgroundServer(config=AppConfig(title="never started"), port=0)
    server.stop()  # must not raise
    assert not server.is_running


def test_background_server_does_not_use_cwd_when_configured_scan_is_unavailable(
    tmp_path: Path,
) -> None:
    scan_dir = tmp_path / "unmounted"
    config = AppConfig(
        configurations=[
            MachineConfiguration(
                name="network",
                scan=(str(scan_dir),),
                extensions=("exe",),
                filters=("installer",),
            )
        ]
    )

    server = BackgroundServer(config=config, port=0)

    assert server.state.active_directory is None
    try:
        server.start()
        response = httpx.get(f"http://127.0.0.1:{server.port}/api/config", timeout=2.0)
        assert response.status_code == 200
        data = response.json()
        assert data["active_directory"] == str(scan_dir)
        assert data["extensions"][0] == "exe"
        assert data["filters"][0] == "installer"
    finally:
        server.stop()


# ---------------------------------------------------------------------------
# Startup group resolution reaches production launches (#255)
# ---------------------------------------------------------------------------


def test_background_server_commits_group_startup_selection(tmp_path: Path) -> None:
    """A multi-folder hostname-matched config starts on the group (#255).

    Given: a config whose hostname-matched machine entry scans two folders
        (only the first existing on disk)
    When: ``BackgroundServer`` constructs its ``ServerState`` — the
        production launcher path that pre-commits the selection and
        therefore bypasses the server's lazy startup block
    Then: BOTH the group name and the primary (first existing) scan root
        are committed, so the picker echoes the 📁 entry and filesystem
        consumers get a real directory
    """
    dir_a = tmp_path / "dir_a"
    dir_a.mkdir()
    dir_b = tmp_path / "dir_b"  # intentionally absent from disk
    config = AppConfig(
        configurations=[
            MachineConfiguration(
                name="prod",
                match=MatchCriteria(hostname=("*",)),
                scan=(str(dir_a), str(dir_b)),
            )
        ]
    )

    server = BackgroundServer(config=config, port=0)

    assert server.state.active_config_name == "prod"
    assert server.state.active_directory == dir_a


def test_background_server_single_folder_startup_stays_path_only(tmp_path: Path) -> None:
    """A single-folder config pre-commits just its path, no group name (#255).

    Given: a hostname-matched machine entry scanning exactly one existing
        folder
    When: ``BackgroundServer`` constructs its ``ServerState``
    Then: ``active_config_name`` stays ``None`` and the path commit is
        unchanged
    """
    dir_a = tmp_path / "dir_a"
    dir_a.mkdir()
    config = AppConfig(
        configurations=[
            MachineConfiguration(
                name="solo",
                match=MatchCriteria(hostname=("*",)),
                scan=(str(dir_a),),
            )
        ]
    )

    server = BackgroundServer(config=config, port=0)

    assert server.state.active_config_name is None
    assert server.state.active_directory == dir_a


def test_background_server_lifecycle() -> None:
    config = AppConfig(title="Test Server")
    server = BackgroundServer(config=config, port=0)  # Ephemeral port
    try:
        server.start()
        time.sleep(0.5)
        assert server.is_running
        assert server.port > 0

        # Verify reachable
        resp = httpx.get(f"http://127.0.0.1:{server.port}/api/health", timeout=2.0)
        assert resp.status_code == 200
        assert resp.json()["status"] == "ok"
    finally:
        server.stop()
        time.sleep(0.5)
        assert not server.is_running


def test_rebind_changes_host_and_reverses(tmp_path: Path) -> None:
    """rebind switches the live bind host; app-state registration exposes it."""
    port = find_available_port(start_port=8000)
    server = BackgroundServer(config=AppConfig(title="rebind"), host="127.0.0.1", port=port)
    server.start()
    try:
        server.rebind("0.0.0.0")
        assert server.host == "0.0.0.0"
        response = httpx.get(f"http://127.0.0.1:{port}/api/health", timeout=2.0)
        assert response.status_code == 200
        # The registration the route layer relies on:
        assert server._app.state.background_server is server
        server.rebind("127.0.0.1")
        response = httpx.get(f"http://127.0.0.1:{port}/api/health", timeout=2.0)
        assert response.status_code == 200
    finally:
        server.stop()


def test_start_and_rebind_succeed_with_timewait_sockets(tmp_path: Path) -> None:
    """A prior server-side close (TIME_WAIT) must not block start or rebind.

    Regression test: uvicorn closes accepted keep-alive connections
    server-side during shutdown, leaving TIME_WAIT sockets pinned to the
    old address for ~15-30 s on macOS. Without ``SO_REUSEADDR`` on the
    listener, the loopback→LAN rebind then failed with ``EADDRINUSE``
    ("Errno 48") even though no listener held the port. Real browsers
    keep connections alive, so this was deterministic in production while
    client-first-closing test HTTP clients masked it.
    """
    port = find_available_port(start_port=8000)

    # Plant a TIME_WAIT socket on the exact address the server will bind:
    # a connection on 127.0.0.1:<port> closed *server-side first*, which is
    # what uvicorn does during shutdown.  The planted sockets set
    # ``SO_REUSEADDR`` because on Linux a TIME_WAIT socket only yields the
    # address to a new bind when *that* socket had the option set — and
    # uvicorn's real sockets do.  (macOS doesn't require this; Linux does.)
    pair_listener = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    pair_listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    pair_listener.bind(("127.0.0.1", port))
    pair_listener.listen(1)
    client_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    client_sock.connect(("127.0.0.1", port))
    conn, _ = pair_listener.accept()
    conn.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    conn.close()  # server side closes first → server side in TIME_WAIT
    pair_listener.close()
    client_sock.close()

    server = BackgroundServer(
        config=AppConfig(title="rebind over timewait"), host="127.0.0.1", port=port
    )
    server.start()
    try:
        server.rebind("0.0.0.0")
        assert server.host == "0.0.0.0"
        response = httpx.get(f"http://127.0.0.1:{port}/api/health", timeout=2.0)
        assert response.status_code == 200
    finally:
        server.stop()


def _wait_for(condition, timeout_s: float = 5.0) -> bool:
    """Poll ``condition`` until truthy or ``timeout_s`` elapsed."""
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        if condition():
            return True
        time.sleep(0.05)
    return condition()


def test_bind_route_rebinds_off_the_serving_thread() -> None:
    """The bind route must not join the server thread it is running on.

    Regression test: the route handler runs on the uvicorn thread, so a
    synchronous ``rebind()`` called ``stop()`` → ``self._thread.join()`` on
    the *current* thread and died with ``RuntimeError: cannot join current
    thread``. The rebind now happens after the response, on a worker thread.
    """
    port = find_available_port(start_port=8000)
    server = BackgroundServer(config=AppConfig(title="route rebind"), host="127.0.0.1", port=port)
    server.start()
    try:
        response = httpx.post(
            f"http://127.0.0.1:{port}/api/system/bind",
            json={"lan": True},
            timeout=5.0,
        )
        assert response.status_code == 200
        assert response.json()["status"] == "rebinding"

        # The rebind completes asynchronously, after the response is sent:
        assert _wait_for(lambda: server.host == "0.0.0.0"), server.host
        health = httpx.get(f"http://127.0.0.1:{port}/api/health", timeout=2.0)
        assert health.status_code == 200
    finally:
        server.stop()


_original_socket_bind = socket.socket.bind


def _bind_rejects_wildcard(sock: socket.socket, addr: tuple[str, int]) -> None:
    """Bind normally except for 0.0.0.0, which is forced to fail (firewall sim)."""
    if addr[0] == "0.0.0.0":
        raise OSError("simulated bind failure for the wildcard address")
    _original_socket_bind(sock, addr)


def test_rebind_failure_reverts_to_previous_host(mocker, tmp_path: Path) -> None:
    """A denied wildcard bind leaves the server serving the original address."""
    mocker.patch.object(socket.socket, "bind", _bind_rejects_wildcard)
    port = find_available_port(start_port=8000)
    server = BackgroundServer(config=AppConfig(title="revert"), host="127.0.0.1", port=port)
    server.start()
    try:
        with pytest.raises(ServerStartError):
            server.rebind("0.0.0.0")
        assert server.host == "127.0.0.1"
        assert server.is_running
        response = httpx.get(f"http://127.0.0.1:{port}/api/health", timeout=2.0)
        assert response.status_code == 200
    finally:
        server.stop()


# ---------------------------------------------------------------------------
# SERVER_STARTED announces the first successful bind (#268 §9)
# ---------------------------------------------------------------------------


def _event_messages(caplog: pytest.LogCaptureFixture, event: str) -> list[str]:
    """Return the captured message lines for one event name."""
    return [r.getMessage() for r in caplog.records if r.getMessage().startswith(event)]


class TestServerStartedAnnouncement:
    """SERVER_STARTED fires once, on the FIRST successful start (#268 §9).

    ``rebind()`` and revert retries go through ``stop()``+``start()`` on
    the SAME instance; the announce flag must survive ``stop()`` (it is
    initialized in ``__init__`` only) so only the initial bind is logged
    — host switches carry ``BIND_CHANGED`` instead.
    """

    def test_first_start_emits_host_and_port(self, caplog: pytest.LogCaptureFixture) -> None:
        server = BackgroundServer(config=AppConfig(title="announce"), port=0)
        try:
            with caplog.at_level(logging.INFO, logger="profiles"):
                server.start()
            started = _event_messages(caplog, "SERVER_STARTED")
            assert len(started) == 1
            assert f'host="{server.host}"' in started[0]
            assert f"port={server.port}" in started[0]
        finally:
            server.stop()

    def test_failed_start_emits_none(self, caplog: pytest.LogCaptureFixture) -> None:
        blocker = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        blocker.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        blocker.bind(("127.0.0.1", 0))
        blocker.listen(1)
        taken_port = blocker.getsockname()[1]
        try:
            server = BackgroundServer(config=AppConfig(title="silent failure"), port=taken_port)
            with (
                caplog.at_level(logging.INFO, logger="profiles"),
                pytest.raises(ServerStartError),
            ):
                server.start()
            assert _event_messages(caplog, "SERVER_STARTED") == []
        finally:
            blocker.close()

    def test_rebind_does_not_re_emit(self, caplog: pytest.LogCaptureFixture) -> None:
        port = find_available_port(start_port=8000)
        server = BackgroundServer(
            config=AppConfig(title="rebind stays silent"), host="127.0.0.1", port=port
        )
        try:
            with caplog.at_level(logging.INFO, logger="profiles"):
                server.start()
                caplog.clear()
                server.rebind("0.0.0.0")
            assert _event_messages(caplog, "SERVER_STARTED") == []
        finally:
            server.stop()

    def test_stop_does_not_reset_the_announce_flag(self, caplog: pytest.LogCaptureFixture) -> None:
        """A restart of the same instance (stop + start) stays silent."""
        server = BackgroundServer(config=AppConfig(title="restart once"), port=0)
        try:
            with caplog.at_level(logging.INFO, logger="profiles"):
                server.start()
                server.stop()
                server.start()
            started = _event_messages(caplog, "SERVER_STARTED")
            assert len(started) == 1
        finally:
            server.stop()

    def test_rebind_route_emits_bind_changed_but_not_second_server_started(
        self, caplog: pytest.LogCaptureFixture
    ) -> None:
        """A LAN rebind logs BIND_CHANGED; SERVER_STARTED stays at exactly one."""
        port = find_available_port(start_port=8000)
        server = BackgroundServer(
            config=AppConfig(title="route events"), host="127.0.0.1", port=port
        )
        try:
            with caplog.at_level(logging.INFO, logger="profiles"):
                server.start()
                response = httpx.post(
                    f"http://127.0.0.1:{port}/api/system/bind",
                    json={"lan": True},
                    timeout=5.0,
                )
                assert response.status_code == 200
                # The worker sets host before start() confirms the bind;
                # wait for the BIND_CHANGED emission itself, not the host.
                assert _wait_for(lambda: _event_messages(caplog, "BIND_CHANGED")), (
                    "rebind worker never emitted BIND_CHANGED"
                )

            assert len(_event_messages(caplog, "SERVER_STARTED")) == 1
            assert len(_event_messages(caplog, "BIND_CHANGED")) == 1
        finally:
            server.stop()
