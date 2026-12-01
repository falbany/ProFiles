"""Test scanner and actions endpoints."""

from __future__ import annotations

import asyncio
import threading
from pathlib import Path
from unittest.mock import patch

import pytest
from httpx import ASGITransport, AsyncClient

from profiles.core.config.models import (
    AppConfig,
    ColumnConfiguration,
    MachineConfiguration,
)
from profiles.core.processing.file_metadata import FileAttrs
from profiles.core.processing.scanner import ScannedFileDynamic
from profiles.server.app import create_app
from profiles.server.state import ServerState


def _row(
    path: Path,
    column_values: dict[str, str],
    attrs: FileAttrs | None = None,
) -> ScannedFileDynamic:
    """Build a cached-result row for server tests (filename = path.name)."""
    return ScannedFileDynamic(
        path=path, column_values=column_values, rel_path=path.name, attrs=attrs
    )


@pytest.fixture
def test_state(tmp_path: Path) -> ServerState:
    test_dir = tmp_path / "programs"
    test_dir.mkdir()
    (test_dir / "app_1.0_PROD.mttl").write_text("launchable")
    config = AppConfig(
        title="Test Bench",
        search_dir=str(test_dir),
        extensions=(".mttl",),
    )
    return ServerState(config=config, active_directory=test_dir)


@pytest.mark.anyio
async def test_scan_and_get_results(test_state: ServerState) -> None:
    app = create_app(test_state)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        # Trigger scan
        post_resp = await client.post(
            "/api/scan",
            json={"extension": ".mttl", "filter_text": "", "recursive": True},
        )
        assert post_resp.status_code == 200
        post_data = post_resp.json()
        assert post_data["count"] >= 1

        # Fetch cached results
        get_resp = await client.get("/api/scan/results")
        assert get_resp.status_code == 200
        results = get_resp.json()
        assert len(results["items"]) >= 1
        assert results["items"][0]["filename"] == "app_1.0_PROD.mttl"


@pytest.mark.anyio
async def test_scan_trigger_unknown_value_is_422_and_never_scans(
    test_state: ServerState,
) -> None:
    """An unknown trigger fails validation: 422 and no scan runs (#268 §2)."""
    app = create_app(test_state)
    with patch(
        "profiles.server.routes.scan.scanner.scan_and_process_dynamic",
        side_effect=AssertionError("scan must not run for an invalid payload"),
    ) as scan_spy:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            resp = await client.post("/api/scan", json={"trigger": "forensic"})
    assert resp.status_code == 422
    scan_spy.assert_not_called()


@pytest.mark.anyio
async def test_scan_trigger_passes_through_to_pipeline(test_state: ServerState) -> None:
    """A valid trigger threads into the scan call; its default keeps it absent."""
    app = create_app(test_state)
    with patch(
        "profiles.server.routes.scan.scanner.scan_and_process_dynamic",
        side_effect=lambda **kwargs: [],
    ) as scan_spy:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            await client.post("/api/scan", json={"trigger": "watch"})
            await client.post("/api/scan", json={})
    triggers = [call.kwargs.get("trigger", "user") for call in scan_spy.call_args_list]
    assert triggers == ["watch", "user"]


@pytest.mark.anyio
async def test_scan_results_contain_hook_metadata(test_state: ServerState) -> None:
    from profiles.core.config.models import WorkflowStep

    test_state.config.launch_hooks = {"*.mttl": (WorkflowStep(action="run", command="echo hook"),)}
    app = create_app(test_state)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        await client.post(
            "/api/scan",
            json={"extension": ".mttl", "filter_text": "", "recursive": True},
        )
        get_resp = await client.get("/api/scan/results")
        assert get_resp.status_code == 200
        items = get_resp.json()["items"]
        assert len(items) >= 1
        assert items[0]["has_hook"] is True
        assert items[0]["hook_pattern"] == "*.mttl"


@pytest.mark.anyio
async def test_late_scan_does_not_replace_newer_scan_results(
    test_state: ServerState,
    tmp_path: Path,
) -> None:
    first_directory = test_state.active_directory
    assert first_directory is not None
    second_directory = tmp_path / "other-programs"
    second_directory.mkdir()
    first_started = threading.Event()
    release_first = threading.Event()

    def delayed_scan(*, directories: str, **_: object) -> list[ScannedFileDynamic]:
        directory = Path(directories)
        if directory == first_directory:
            first_started.set()
            if not release_first.wait(timeout=5):
                raise TimeoutError("First scan was not released")
            filename = "first.mttl"
        else:
            filename = "second.mttl"
        return [
            ScannedFileDynamic(
                path=directory / filename,
                column_values={},
                rel_path=filename,
            )
        ]

    app = create_app(test_state)
    with patch(
        "profiles.server.routes.scan.scanner.scan_and_process_dynamic",
        side_effect=delayed_scan,
    ):
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            first_task = asyncio.create_task(
                client.post(
                    "/api/scan",
                    json={"directory": str(first_directory), "recursive": True},
                )
            )
            try:
                assert await asyncio.to_thread(first_started.wait, timeout=5)
                second_response = await client.post(
                    "/api/scan",
                    json={"directory": str(second_directory), "recursive": True},
                )
                assert second_response.status_code == 200
            finally:
                release_first.set()

            first_response = await first_task
            results_response = await client.get("/api/scan/results")

    assert first_response.status_code == 200
    assert results_response.json()["items"][0]["filename"] == "second.mttl"


@pytest.mark.anyio
async def test_scan_uses_config_exclusions_and_columns(test_state: ServerState) -> None:
    test_state.config.search_exclude_dirs = ("build",)
    test_state.config.search_exclude_files = ("*.tmp",)
    test_state.config.column_names = ("File", "Version")
    test_state.config.column_headers = ("File", "Version")
    test_state.config.columns = {"File": object(), "Version": object()}

    app = create_app(test_state)
    with patch(
        "profiles.server.routes.scan.scanner.scan_and_process_dynamic", return_value=[]
    ) as scan_mock:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            resp = await client.post(
                "/api/scan",
                json={
                    "directory": str(test_state.active_directory),
                    "extension": ".mttl",
                    "filter_text": "",
                    "recursive": True,
                },
            )

    assert resp.status_code == 200
    kwargs = scan_mock.call_args.kwargs
    # Exclusions (exclude_dirs/exclude_files) are no longer passed by the
    # route: they now resolve inside scan_and_process_dynamic via `config`
    # (covered by the core scanner tests).
    assert kwargs["config"] is test_state.config
    assert kwargs["column_names"] == ("File", "Version")
    assert kwargs["columns"] == test_state.config.columns


@pytest.mark.anyio
async def test_results_sorted_naturally_by_column(test_state: ServerState, tmp_path: Path) -> None:
    """Sorting reorders the whole result set, with digits compared numerically."""
    scan_state = ServerState(config=test_state.config, active_directory=test_state.active_directory)
    scan_state.cached_results = [
        ScannedFileDynamic(
            path=tmp_path / f"item_{n}_prod.mttl", column_values={"Type": "prod"}, rel_path=""
        )
        for n in (10, 2, 1)
    ]

    app = create_app(scan_state)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        ascending = await client.get("/api/scan/results", params={"sort_by": "Type"})
        # "prod" is identical on every row, so the tie-break falls back to the
        # file name and 1 < 2 < 10 (natural, not lexicographic).
        assert [r["filename"] for r in ascending.json()["items"]] == [
            "item_1_prod.mttl",
            "item_2_prod.mttl",
            "item_10_prod.mttl",
        ]
        assert ascending.json()["sort_by"] == "Type"
        assert ascending.json()["sort_dir"] == "asc"

        descending = await client.get(
            "/api/scan/results", params={"sort_by": "Type", "sort_dir": "desc"}
        )
        assert [r["filename"] for r in descending.json()["items"]] == [
            "item_10_prod.mttl",
            "item_2_prod.mttl",
            "item_1_prod.mttl",
        ]
        assert descending.json()["sort_dir"] == "desc"


@pytest.mark.anyio
async def test_results_sort_applies_before_paging(test_state: ServerState, tmp_path: Path) -> None:
    """A page taken from a sorted list keeps the same order as the full list."""
    scan_state = ServerState(config=test_state.config, active_directory=test_state.active_directory)
    scan_state.cached_results = [
        ScannedFileDynamic(
            path=tmp_path / f"file_{i}.mttl", column_values={"Type": f"t{i}"}, rel_path=""
        )
        for i in range(5)
    ]

    app = create_app(scan_state)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        full = await client.get("/api/scan/results", params={"sort_by": "Type", "sort_dir": "desc"})
        page = await client.get(
            "/api/scan/results",
            params={"sort_by": "Type", "sort_dir": "desc", "offset": 1, "limit": 2},
        )

    full_names = [r["filename"] for r in full.json()["items"]]
    assert full_names == ["file_4.mttl", "file_3.mttl", "file_2.mttl", "file_1.mttl", "file_0.mttl"]
    assert [r["filename"] for r in page.json()["items"]] == full_names[1:3]
    assert page.json()["has_more"] is True


@pytest.mark.anyio
async def test_results_unknown_sort_column_keeps_scan_order(test_state: ServerState) -> None:
    """An unknown column is ignored rather than emptying or reordering the list."""
    scan_state = ServerState(config=test_state.config, active_directory=test_state.active_directory)
    scan_state.cached_results = [
        ScannedFileDynamic(
            path=test_state.active_directory / "b.mttl", column_values={}, rel_path=""
        ),
        ScannedFileDynamic(
            path=test_state.active_directory / "a.mttl", column_values={}, rel_path=""
        ),
    ]

    app = create_app(scan_state)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get("/api/scan/results", params={"sort_by": "Nope"})

    filenames = [r["filename"] for r in response.json()["items"]]
    assert filenames == ["b.mttl", "a.mttl"]
    assert "sort_by" not in response.json()


@pytest.mark.anyio
async def test_scan_applies_exclusions_from_config_matching_scan_path(
    test_state: ServerState,
) -> None:
    excluded_by_config = test_state.active_directory / "release_tmp.mttl"
    excluded_by_config.write_text("exclude", encoding="utf-8")
    excluded_by_config2 = test_state.active_directory / "release.bak"
    excluded_by_config2.write_text("exclude", encoding="utf-8")
    excluded_dir = test_state.active_directory / "tmp"
    excluded_dir.mkdir()
    (excluded_dir / "nested.mttl").write_text("exclude", encoding="utf-8")
    test_state.config.search_exclude_dirs = ("tmp",)
    test_state.config.search_exclude_files = ("*.bak",)
    test_state.config.configurations = [
        MachineConfiguration(
            name="programs",
            scan=(str(test_state.active_directory),),
            search_exclude_files=("*tmp*", "*.bak"),
        )
    ]
    app = create_app(test_state)

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        scan_response = await client.post(
            "/api/scan",
            json={"recursive": True},
        )
        results_response = await client.get("/api/scan/results")

    assert scan_response.status_code == 200
    assert results_response.status_code == 200
    filenames = [item["filename"] for item in results_response.json()["items"]]
    assert "release_tmp.mttl" not in filenames
    assert "release.bak" not in filenames
    assert "nested.mttl" not in filenames
    assert "app_1.0_PROD.mttl" in filenames


@pytest.mark.anyio
async def test_scan_legacy_recursive_flag_flat_and_deep(
    test_state: ServerState,
) -> None:
    """The legacy ``recursive`` request field (stale cached client) still works."""
    sub = test_state.active_directory / "sub"
    sub.mkdir()
    (sub / "nested.mttl").write_text("nested", encoding="utf-8")
    test_state.config.configurations = [
        MachineConfiguration(
            name="programs",
            scan=(str(test_state.active_directory),),
        )
    ]
    app = create_app(test_state)

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        # recursive=false scans the selected directory only.
        await client.post("/api/scan", json={"recursive": False})
        flat_response = await client.get("/api/scan/results")
        flat_names = [item["filename"] for item in flat_response.json()["items"]]
        assert "app_1.0_PROD.mttl" in flat_names
        assert "nested.mttl" not in flat_names

        # recursive=true counterpart finds the subdirectory file.
        await client.post("/api/scan", json={"recursive": True})
        deep_response = await client.get("/api/scan/results")
        deep_names = [item["filename"] for item in deep_response.json()["items"]]
        assert "app_1.0_PROD.mttl" in deep_names
        assert "nested.mttl" in deep_names


@pytest.mark.anyio
async def test_actions_hash(test_state: ServerState, tmp_path: Path) -> None:
    target_file = tmp_path / "programs" / "app_1.0_PROD.mttl"
    app = create_app(test_state)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        resp = await client.post(
            "/api/actions/hash",
            json={"file_path": str(target_file), "algorithm": "md5"},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert "hash" in data
        assert len(data["hash"]) == 32  # MD5 hex length


@pytest.mark.anyio
@pytest.mark.parametrize(("launch_result", "expected_status"), [(True, 200), (False, 400)])
async def test_launch_with_args_handles_boolean_result(
    test_state: ServerState,
    tmp_path: Path,
    launch_result: bool,
    expected_status: int,
) -> None:
    target_file = tmp_path / "programs" / "app_1.0_PROD.mttl"
    app = create_app(test_state)

    with patch(
        "profiles.server.routes.actions.actions.launch_file_with_args",
        return_value=launch_result,
    ) as launch_mock:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.post(
                "/api/actions/launch-with-args",
                json={"file_path": str(target_file), "args": "--preview"},
            )

    assert response.status_code == expected_status
    launch_mock.assert_called_once_with(target_file, "--preview")


@pytest.mark.anyio
async def test_scan_keeps_symlink_form_of_requested_directory(
    test_state: ServerState,
    tmp_path: Path,
) -> None:
    """The requested directory form is stored verbatim, not resolved.

    Path.resolve() rewrites Windows mapped network drives (M:/...) to their
    UNC target; the scan root must keep the form the client sent. A symlink
    stands in for that transformation on every platform, and result rows —
    built under the scan root — inherit the same form.
    """
    real_dir = tmp_path / "real-programs"
    real_dir.mkdir()
    (real_dir / "app_1.0_PROD.mttl").write_text("launchable")
    link = tmp_path / "link-programs"
    link.symlink_to(real_dir, target_is_directory=True)

    app = create_app(test_state)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post("/api/scan", json={"directory": str(link), "recursive": True})
        assert response.status_code == 200
        assert test_state.active_directory == link
        results = await client.get("/api/scan/results")

    items = results.json()["items"]
    assert len(items) >= 1
    assert items[0]["path"].startswith(str(link))


@pytest.mark.anyio
async def test_scan_events_payload_includes_progress(test_state: ServerState) -> None:
    """The status payload carries progress alongside the existing fields."""
    from profiles.server.routes.scan import scan_status_payload

    payload = scan_status_payload(test_state)
    assert set(payload) >= {"in_progress", "count", "progress", "directory"}
    assert payload["progress"] == 0


@pytest.mark.anyio
async def test_scan_progress_reset_survives_missing_directory(
    test_state: ServerState, tmp_path: Path
) -> None:
    """A scan of a nonexistent directory still resets the counter (the
    early return sits after the reset)."""
    test_state.scan_progress_count = 99
    app = create_app(test_state)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        resp = await client.post(
            "/api/scan",
            json={"directory": str(tmp_path / "nope"), "extension": ".mttl", "recursive": True},
        )
        assert resp.json()["warning"] == "Directory does not exist"
    assert test_state.scan_progress_count == 0


@pytest.mark.anyio
async def test_scan_progress_generation_guard(test_state: ServerState) -> None:
    """Callbacks from a scan superseded mid-flight write nothing."""
    captured: dict = {}

    def fake_scan(*args: object, **kwargs: object) -> list:
        captured["on_progress"] = kwargs.get("on_progress")
        test_state.scan_generation += 1  # a newer scan supersedes this one
        return []

    app = create_app(test_state)
    with patch("profiles.core.processing.scanner.scan_and_process_dynamic", fake_scan):
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            await client.post("/api/scan", json={"extension": ".mttl", "recursive": True})
            if captured["on_progress"] is not None:
                captured["on_progress"](500)
    assert captured["on_progress"] is not None
    assert test_state.scan_progress_count == 0


@pytest.mark.anyio
async def test_scan_events_wire_payload_is_valid_json(test_state: ServerState) -> None:
    """The SSE wire `data:` field must be machine-parseable JSON.

    Browser EventSource clients `JSON.parse` the data field; the installed
    sse-starlette str()-ifies dict payloads (Python repr: single quotes,
    capitalized booleans), so the route must pre-serialize the payload
    itself. Regression test for the #152 live-verification finding — this
    wire-format defect is why the endpoint was dead surface in #143. Runs
    against a real uvicorn server: ASGITransport buffers the whole body,
    so an infinite SSE stream can never be read in-process.
    """
    import json as _json

    import uvicorn

    app = create_app(test_state)
    config = uvicorn.Config(app, host="127.0.0.1", port=0, log_level="warning", lifespan="off")
    server = uvicorn.Server(config)
    serve_task = asyncio.create_task(server.serve())
    try:
        for _ in range(100):
            if server.started:
                break
            await asyncio.sleep(0.05)
        assert server.started, "uvicorn did not start in time"
        port = server.servers[0].sockets[0].getsockname()[1]

        async with (
            AsyncClient() as client,
            client.stream("GET", f"http://127.0.0.1:{port}/api/scan/events") as resp,
        ):
            chunk = await asyncio.wait_for(resp.aiter_bytes().__anext__(), timeout=3.0)
    finally:
        server.should_exit = True
        await asyncio.wait_for(serve_task, timeout=5.0)

    text = chunk.decode("utf-8", errors="replace")
    data_lines = [ln for ln in text.splitlines() if ln.startswith("data:")]
    assert data_lines, f"no data: line in first SSE chunk: {text!r}"
    payload = _json.loads(data_lines[0].removeprefix("data:").strip())
    assert set(payload) >= {"in_progress", "count", "progress", "directory"}


# ---------------------------------------------------------------------------
# Typed sort + attrs payload on attribute-backed columns (#227, Task 7)
# ---------------------------------------------------------------------------

_10_MB = FileAttrs(10485760, 1700000000.0, 1699000000.0)
_900_KB = FileAttrs(921600, 1700000001.0, 1699000001.0)


def _attr_bench_state(test_state: ServerState, rows: list[ScannedFileDynamic]) -> ServerState:
    """State with Size/Modified attribute columns and pre-built result rows."""
    scan_state = ServerState(config=test_state.config, active_directory=test_state.active_directory)
    scan_state.config.columns = {
        "Size": ColumnConfiguration(match="size"),
        "Modified": ColumnConfiguration(match="modified"),
    }
    scan_state.cached_results = rows
    return scan_state


@pytest.mark.anyio
async def test_results_attr_column_sorts_typed_ascending(
    test_state: ServerState, tmp_path: Path
) -> None:
    """An attribute-backed column sorts by raw bytes: 900 KB before 10 MB.

    Text/natural sort would put "10 MB" (10 < 900) first; the typed key
    must rank 921600 < 10485760 instead.
    """
    scan_state = _attr_bench_state(
        test_state,
        [
            _row(tmp_path / "big_10mb.mttl", {"Size": "10 MB"}, _10_MB),
            _row(tmp_path / "small_900kb.mttl", {"Size": "900 KB"}, _900_KB),
        ],
    )

    app = create_app(scan_state)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get(
            "/api/scan/results", params={"sort_by": "Size", "sort_dir": "asc"}
        )

    payload = response.json()
    assert [item["filename"] for item in payload["items"]] == [
        "small_900kb.mttl",
        "big_10mb.mttl",
    ]
    assert payload["sort_by"] == "Size"
    assert payload["sort_dir"] == "asc"


@pytest.mark.anyio
async def test_results_attr_column_sorts_typed_descending(
    test_state: ServerState, tmp_path: Path
) -> None:
    """sort_dir=desc reverses the attr-backed rows: 10 MB before 900 KB."""
    scan_state = _attr_bench_state(
        test_state,
        [
            _row(tmp_path / "big_10mb.mttl", {"Size": "10 MB"}, _10_MB),
            _row(tmp_path / "small_900kb.mttl", {"Size": "900 KB"}, _900_KB),
        ],
    )

    app = create_app(scan_state)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get(
            "/api/scan/results", params={"sort_by": "Size", "sort_dir": "desc"}
        )

    payload = response.json()
    assert [item["filename"] for item in payload["items"]] == [
        "big_10mb.mttl",
        "small_900kb.mttl",
    ]
    assert payload["sort_dir"] == "desc"


@pytest.mark.anyio
async def test_results_rows_without_attrs_sort_last_both_directions(
    test_state: ServerState, tmp_path: Path
) -> None:
    """Rows lacking a stat snapshot trail the attr-backed rows in asc AND desc.

    The attrs-less row carries "500 B" — mid-pack under a text sort — so
    landing last in both directions pins the typed path, not the text value.
    """
    scan_state = _attr_bench_state(
        test_state,
        [
            _row(tmp_path / "a_10mb.mttl", {"Size": "10 MB"}, _10_MB),
            _row(tmp_path / "b_900kb.mttl", {"Size": "900 KB"}, _900_KB),
            _row(tmp_path / "c_nostat.mttl", {"Size": "500 B"}, None),
        ],
    )

    app = create_app(scan_state)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        ascending = await client.get(
            "/api/scan/results", params={"sort_by": "Size", "sort_dir": "asc"}
        )
        descending = await client.get(
            "/api/scan/results", params={"sort_by": "Size", "sort_dir": "desc"}
        )

    assert [item["filename"] for item in ascending.json()["items"]] == [
        "b_900kb.mttl",
        "a_10mb.mttl",
        "c_nostat.mttl",
    ]
    assert [item["filename"] for item in descending.json()["items"]] == [
        "a_10mb.mttl",
        "b_900kb.mttl",
        "c_nostat.mttl",
    ]


@pytest.mark.anyio
async def test_results_non_attribute_column_keeps_natural_sort(
    test_state: ServerState, tmp_path: Path
) -> None:
    """A configured non-attribute column still sorts on its natural text key."""
    scan_state = ServerState(config=test_state.config, active_directory=test_state.active_directory)
    scan_state.config.columns = {
        "File": ColumnConfiguration(match="filename"),
        "Size": ColumnConfiguration(match="size"),
    }
    scan_state.cached_results = [
        _row(
            tmp_path / f"item_{n}_prod.mttl",
            {"File": f"item_{n}", "Size": "1 MB"},
            FileAttrs(1048576, 1700000000.0 + n, 1699000000.0),
        )
        for n in (10, 2, 1)
    ]

    app = create_app(scan_state)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get("/api/scan/results", params={"sort_by": "File"})

    assert [item["filename"] for item in response.json()["items"]] == [
        "item_1_prod.mttl",
        "item_2_prod.mttl",
        "item_10_prod.mttl",
    ]


@pytest.mark.anyio
async def test_results_payload_carries_attrs(test_state: ServerState, tmp_path: Path) -> None:
    """Items serialize the stat snapshot; rows without one carry null."""
    scan_state = ServerState(config=test_state.config, active_directory=test_state.active_directory)
    scan_state.cached_results = [
        _row(tmp_path / "statted.mttl", {"Size": "10 MB"}, _10_MB),
        _row(tmp_path / "bare.mttl", {"Size": "1 MB"}, None),
    ]

    app = create_app(scan_state)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get("/api/scan/results")

    by_name = {item["filename"]: item for item in response.json()["items"]}
    assert by_name["statted.mttl"]["attrs"] == {
        "size_bytes": 10485760,
        "mtime": 1700000000.0,
        "birthtime": 1699000000.0,
    }
    assert by_name["bare.mttl"]["attrs"] is None


@pytest.mark.anyio
@pytest.mark.parametrize(
    ("sort_column", "columns"),
    [
        pytest.param(
            "Kind", {"Size": ColumnConfiguration(match="size")}, id="column-missing-from-config"
        ),
        pytest.param("Size", {}, id="empty-columns"),
    ],
)
async def test_results_unconfigured_column_keeps_natural_sort(
    test_state: ServerState,
    tmp_path: Path,
    sort_column: str,
    columns: dict[str, ColumnConfiguration],
) -> None:
    """A column absent from config.columns falls back to the natural key.

    Guards against keying every sort by attrs: only configured attribute
    keywords route to the typed path.
    """
    scan_state = ServerState(config=test_state.config, active_directory=test_state.active_directory)
    scan_state.config.columns = columns
    scan_state.cached_results = [
        _row(
            tmp_path / f"unit_{n}.mttl",
            {sort_column: f"unit_{n}"},
            FileAttrs(1048576, 1700000000.0, 1699000000.0),
        )
        for n in (10, 2)
    ]

    app = create_app(scan_state)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get("/api/scan/results", params={"sort_by": sort_column})

    assert [item["filename"] for item in response.json()["items"]] == [
        "unit_2.mttl",
        "unit_10.mttl",
    ]


# ---------------------------------------------------------------------------
# Scan depth on POST /api/scan (#240, Task 2)
# ---------------------------------------------------------------------------


def _make_depth_tree(tmp_path: Path) -> None:
    """Build the depth fixture tree (same shape as the Task 1 core tests).

    Creates ``root/{f1.mttl, l1/{f2.mttl, l2/{f3.mttl, l3/{f4.mttl}}}}`` —
    one ``.mttl`` file per level: level 0 (root), 1, 2 and 3 below the root.
    """
    l2 = tmp_path / "l1" / "l2"
    l3 = l2 / "l3"
    l3.mkdir(parents=True)
    (tmp_path / "f1.mttl").write_text("1")
    (tmp_path / "l1" / "f2.mttl").write_text("2")
    (l2 / "f3.mttl").write_text("3")
    (l3 / "f4.mttl").write_text("4")


@pytest.fixture
def depth_state(tmp_path: Path) -> ServerState:
    """State rooted at the depth tree, with no depth configured.

    ``config.max_search_depth`` stays at the default (10) so the depth the
    route picks is the only boundary in play; the tree root IS the active
    directory so a bodyless scan still walks it.
    """
    _make_depth_tree(tmp_path)
    config = AppConfig(
        title="Test Bench",
        search_dir=str(tmp_path),
        extensions=(".mttl",),
    )
    return ServerState(config=config, active_directory=tmp_path)


@pytest.mark.anyio
async def test_max_depth_one_scans_root_only(depth_state: ServerState, tmp_path: Path) -> None:
    """max_depth=1 derives non-recursive intent: root files only (#240)."""
    app = create_app(depth_state)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        resp = await client.post("/api/scan", json={"directory": str(tmp_path), "max_depth": 1})

    assert resp.status_code == 200
    assert resp.json()["count"] == 1


@pytest.mark.anyio
async def test_max_depth_two_scans_two_levels(depth_state: ServerState, tmp_path: Path) -> None:
    """max_depth=2 scans the root plus two levels below it (#240)."""
    app = create_app(depth_state)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        resp = await client.post("/api/scan", json={"directory": str(tmp_path), "max_depth": 2})

    assert resp.status_code == 200
    assert resp.json()["count"] == 3


@pytest.mark.anyio
async def test_legacy_recursive_false_root_only(depth_state: ServerState, tmp_path: Path) -> None:
    """The legacy checkbox keeps its meaning: recursive=False scans root only."""
    app = create_app(depth_state)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        resp = await client.post("/api/scan", json={"directory": str(tmp_path), "recursive": False})

    assert resp.status_code == 200
    assert resp.json()["count"] == 1


@pytest.mark.anyio
async def test_no_fields_defaults_recursive(depth_state: ServerState) -> None:
    """An empty body (stale client) keeps today's meaning.

    Neither field sent → recursive scan at the config-chain depth (default
    10): the whole 4-level tree comes back.
    """
    app = create_app(depth_state)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        resp = await client.post("/api/scan", json={})

    assert resp.status_code == 200
    assert resp.json()["count"] == 4


# ---------------------------------------------------------------------------
# The ∞ sentinel below the UI (#240, final review): the dropdown's
# "unlimited" option sends the int32 sentinel; the API must walk past the
# 25-entry UI cap without tripping the walker budget.
# ---------------------------------------------------------------------------

_SENTINEL_DEPTH = 2_147_483_647  # int32 max — the UI "unlimited" pick
_DEEP_TREE_FILE_COUNT = 31  # f1 at the root + one file per level l1..l30


def _make_deep_tree(tmp_path: Path) -> None:
    """Build a 30-level nested tree, one ``.mttl`` file per level.

    Extends the :func:`_make_depth_tree` shape: ``root/{f1.mttl,
    l1/{f2.mttl, ..., l30/{f31.mttl}}}`` — a file at depth 0 (root) and
    at every level 1..30 below it, well past the config default (10) and
    the 25-entry UI dropdown.
    """
    current = tmp_path
    (current / "f1.mttl").write_text("1")
    for level in range(1, 31):
        current = current / f"l{level}"
        current.mkdir(parents=True)
        (current / f"f{level + 1}.mttl").write_text(str(level + 1))


@pytest.fixture
def deep_tree_state(tmp_path: Path) -> ServerState:
    """State rooted at the 30-level deep tree, default config depth (10).

    ``config.max_search_depth`` stays at the default so the request's
    ``max_depth`` is the only boundary in play.
    """
    _make_deep_tree(tmp_path)
    config = AppConfig(
        title="Test Bench",
        search_dir=str(tmp_path),
        extensions=(".mttl",),
    )
    return ServerState(config=config, active_directory=tmp_path)


@pytest.mark.anyio
async def test_max_depth_sentinel_scans_everything(
    deep_tree_state: ServerState, tmp_path: Path
) -> None:
    """The int32 sentinel walks EVERY level — nothing stops below the tree.

    Pydantic accepts the sentinel (``ge=1``, no upper bound — the 25-entry
    cap is UI-side) and the walker's ``current_depth > max_depth`` budget
    never trips below it: all 31 files, down to level 30, come back.
    """
    app = create_app(deep_tree_state)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        resp = await client.post(
            "/api/scan", json={"directory": str(tmp_path), "max_depth": _SENTINEL_DEPTH}
        )

    assert resp.status_code == 200
    assert resp.json()["count"] == _DEEP_TREE_FILE_COUNT


# ---------------------------------------------------------------------------
# Explicit-directory scans clear the group selection (#255)
# ---------------------------------------------------------------------------


@pytest.mark.anyio
async def test_scan_with_explicit_directory_clears_group_selection(
    test_state: ServerState, tmp_path: Path
) -> None:
    """POST /api/scan with an explicit path re-commits a plain path (#255).

    Given: a session whose committed selection is the ``prod`` group
    When: a scan targets an explicit directory
    Then: ``active_config_name`` clears and ``active_directory`` is the
        scanned path — the echo reverts from the group name
    """
    explicit_dir = tmp_path / "explicit"
    explicit_dir.mkdir()
    (explicit_dir / "app_2.0.mttl").write_text("launchable")
    test_state.active_directory = explicit_dir
    test_state.active_config_name = "prod"

    app = create_app(test_state)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        resp = await client.post(
            "/api/scan",
            json={"directory": str(explicit_dir), "extension": ".mttl", "recursive": True},
        )

    assert resp.status_code == 200
    assert resp.json()["count"] >= 1
    assert test_state.active_config_name is None
    assert test_state.active_directory == explicit_dir


# ---------------------------------------------------------------------------
# Multi-root scans for config-group selections (#255, Task 6)
# ---------------------------------------------------------------------------


def _group_state(scan: tuple[str, ...], active_directory: Path | None) -> ServerState:
    """State whose ``prod`` machine config scans *scan* (a multi-folder group)."""
    config = AppConfig(
        title="Test Bench",
        extensions=(".mttl",),
        configurations=[MachineConfiguration(name="prod", scan=scan)],
    )
    return ServerState(config=config, active_directory=active_directory)


@pytest.mark.anyio
async def test_scan_group_merges_and_dedups(tmp_path: Path) -> None:
    """Group selection scans both roots; a file present in both appears once (#255).

    Given: the ``prod`` config scanning two overlapping roots (``dir_a``
        and ``dir_a/sub``) whose shared subtree holds two files
    When: a scan is posted with the group NAME ``prod``
    Then: the merged scan yields each physical file exactly once — the
        duplicated subtree is deduplicated by resolved absolute path
        (Review Focus 2) — and the echo carries the group label
    """
    dir_a = tmp_path / "dir_a"
    dir_b = dir_a / "sub"
    dir_b.mkdir(parents=True)
    (dir_b / "x.lnk").write_text("x", encoding="utf-8")
    (dir_b / "y.lnk").write_text("y", encoding="utf-8")
    state = _group_state((str(dir_a), str(dir_b)), dir_a)

    app = create_app(state)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        resp = await client.post(
            "/api/scan",
            json={"directory": "prod", "extension": "", "filter_text": "", "recursive": True},
        )

    body = resp.json()
    assert resp.status_code == 200
    assert body["count"] == 2
    assert body["directory"] == "prod (2 folders)"
    assert "warning" not in body


@pytest.mark.anyio
async def test_scan_group_with_missing_root_warns(tmp_path: Path) -> None:
    """A group with one dead root scans the live one and names the dead (#255)."""
    dir_a = tmp_path / "dir_a"
    dir_a.mkdir()
    (dir_a / "app_1.0.mttl").write_text("a", encoding="utf-8")
    (dir_a / "app_2.0.mttl").write_text("b", encoding="utf-8")
    ghost = str(tmp_path / "ghost")
    state = _group_state((str(dir_a), ghost), dir_a)

    app = create_app(state)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        resp = await client.post("/api/scan", json={"directory": "prod", "recursive": True})

    body = resp.json()
    assert resp.status_code == 200
    assert body["count"] == 2
    assert body["warning"] == f"1 of 2 folders do not exist: {ghost}"


@pytest.mark.anyio
async def test_scan_single_missing_directory_unchanged(
    test_state: ServerState, tmp_path: Path
) -> None:
    """A single missing path keeps today's byte-identical response (#255)."""
    missing = tmp_path / "nope"
    app = create_app(test_state)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        resp = await client.post(
            "/api/scan",
            json={"directory": str(missing), "extension": ".mttl", "recursive": True},
        )

    assert resp.status_code == 200
    assert resp.json() == {
        "count": 0,
        "directory": str(missing),
        "warning": "Directory does not exist",
    }


@pytest.mark.anyio
async def test_scan_group_all_missing_400s(tmp_path: Path) -> None:
    """A group whose roots are ALL dead is refused, naming every folder (#255)."""
    ghost_a = str(tmp_path / "ghost-a")
    ghost_b = str(tmp_path / "ghost-b")
    state = _group_state((ghost_a, ghost_b), None)

    app = create_app(state)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        resp = await client.post("/api/scan", json={"directory": "prod", "recursive": True})

    assert resp.status_code == 400
    assert resp.json()["detail"] == f"None of the 2 folders exists: {ghost_a}, {ghost_b}"


@pytest.mark.anyio
async def test_scan_payload_directory_name_resolves(tmp_path: Path) -> None:
    """Posting a config NAME with an empty selection state resolves the group (#255).

    Given: an empty selection state (no committed directory, no name)
    When: a scan is posted with the group NAME ``prod``
    Then: the group commits (name echo + primary anchor) and both roots
        are scanned in one pass
    """
    dir_a = tmp_path / "dir_a"
    dir_b = tmp_path / "dir_b"
    dir_a.mkdir()
    dir_b.mkdir()
    (dir_a / "p1.lnk").write_text("1", encoding="utf-8")
    (dir_b / "p2.lnk").write_text("2", encoding="utf-8")
    state = _group_state((str(dir_a), str(dir_b)), None)

    app = create_app(state)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        resp = await client.post("/api/scan", json={"directory": "prod", "recursive": True})

    body = resp.json()
    assert resp.status_code == 200
    assert body["count"] == 2
    assert body["directory"] == "prod (2 folders)"
    assert state.active_config_name == "prod"
    assert state.active_directory == dir_a


@pytest.mark.anyio
async def test_scan_single_folder_flows_unchanged(test_state: ServerState) -> None:
    """An explicit existing path behaves exactly as before #255 (#255).

    Given: the pre-#255 single-folder bench state
    When: a scan targets the directory by explicit path
    Then: the response shape is unchanged — no ``warning`` key, the path
        echo, and the same cached results
    """
    scan_dir = test_state.active_directory
    assert scan_dir is not None
    app = create_app(test_state)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        resp = await client.post(
            "/api/scan",
            json={"directory": str(scan_dir), "extension": ".mttl", "recursive": True},
        )
        results = await client.get("/api/scan/results")

    body = resp.json()
    assert resp.status_code == 200
    assert body["count"] >= 1
    assert body["directory"] == str(scan_dir)
    assert "warning" not in body
    assert results.json()["items"][0]["filename"] == "app_1.0_PROD.mttl"
