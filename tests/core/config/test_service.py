"""Tests for profiles.core.config.service — domain operations over AppConfig."""

from __future__ import annotations

from pathlib import Path

import pytest

from profiles.core.config import service as config_service
from profiles.core.config.models import AppConfig, MachineConfiguration, MatchCriteria
from profiles.core.config.reader import ConfigReader
from profiles.core.config.service import (
    find_configuration_by_hostname,
    resolve_commit_pair,
    resolve_selection,
)


def _config_with_configs(configs: dict[str, MachineConfiguration]) -> AppConfig:
    """Build an AppConfig from a ``{name: MachineConfiguration}`` mapping."""
    return AppConfig(configurations=list(configs.values()))


class TestFindConfigurationByHostname:
    """ConfigReader.find_configuration_by_hostname."""

    def test_exact_match(self, tmp_path: Path) -> None:
        conf = tmp_path / ".profiles"
        conf.write_text(
            "version: 1\n"
            "configs:\n"
            "  c1:\n"
            "    match:\n"
            "      hostname: [PC-01]\n"
            "    scan: [M:/dir1]\n"
            "  c2:\n"
            "    match:\n"
            "      hostname: [PC-02]\n"
            "    scan: [M:/dir2]\n",
            encoding="utf-8",
        )
        reader = ConfigReader(conf)
        config = reader.load()
        result = find_configuration_by_hostname(config, "PC-02")
        assert result is not None
        assert result.scan == ("M:/dir2",)

    def test_case_insensitive(self, tmp_path: Path) -> None:
        conf = tmp_path / ".profiles"
        conf.write_text(
            "version: 1\nconfigs:\n  c1:\n    match:\n      hostname: [My-Host]\n    scan: [M:/dir]\n",
            encoding="utf-8",
        )
        reader = ConfigReader(conf)
        config = reader.load()
        result = find_configuration_by_hostname(config, "my-host")
        assert result is not None
        assert result.scan == ("M:/dir",)

    def test_no_match_returns_first(self, tmp_path: Path) -> None:
        conf = tmp_path / ".profiles"
        conf.write_text(
            "version: 1\nconfigs:\n  c1:\n    match:\n      hostname: [PC-01]\n    scan: [M:/dir1]\n",
            encoding="utf-8",
        )
        reader = ConfigReader(conf)
        config = reader.load()
        result = find_configuration_by_hostname(config, "NONEXISTENT")
        assert result is not None
        assert result.match.hostname == ("PC-01",)

    def test_no_configurations(self, tmp_path: Path) -> None:
        conf = tmp_path / ".profiles"
        conf.write_text("version: 1\ndefaults:\n  release: '1.0'\n", encoding="utf-8")
        reader = ConfigReader(conf)
        config = reader.load()
        result = find_configuration_by_hostname(config, "ANYTHING")
        assert result is None

    def test_with_explicit_config(self, tmp_path: Path) -> None:
        """Pass an AppConfig directly instead of loading fresh."""
        config = AppConfig(
            configurations=[
                MachineConfiguration(match=MatchCriteria(hostname=["PC-X"]), scan=["M:/x"]),
            ],
        )
        result = find_configuration_by_hostname(config, "PC-X")
        assert result is not None
        assert result.scan == ("M:/x",)


class TestDirectoryComboboxValues:
    """config_service.get_directory_combobox_values."""

    def test_returns_directory_entries(self, tmp_path: Path) -> None:
        """Entries include config names and scan paths."""
        from profiles.core.config.service import get_directory_combobox_values

        config = AppConfig(
            configurations=[
                MachineConfiguration(
                    name="prod",
                    match=MatchCriteria(hostname=["prod-host"]),
                    scan=["/prod/path1", "/prod/path2"],
                ),
                MachineConfiguration(
                    name="dev",
                    match=MatchCriteria(hostname=["dev-host"]),
                    scan=["/dev/path"],
                ),
            ],
        )
        entries = get_directory_combobox_values(config)
        labels = [e.label for e in entries]
        assert "prod" in labels
        # dev has a single scan path: no 📁 group entry (#255) — only its 📄 path.
        assert all(not (e.label == "dev" and e.icon == "📁") for e in entries)
        assert "/prod/path1" in labels
        assert "/prod/path2" in labels
        assert "/dev/path" in labels
        # Config entries have multiple paths
        prod_entry = next(e for e in entries if e.label == "prod")
        assert prod_entry.paths == ["/prod/path1", "/prod/path2"]
        assert prod_entry.icon == "📁"
        # Individual path entries
        path_entry = next(e for e in entries if e.label == "/prod/path1")
        assert path_entry.paths == ["/prod/path1"]
        assert path_entry.icon == "📄"

    def test_no_configurations_returns_search_dir(self) -> None:
        """When no configs, falls back to search_dir."""
        from profiles.core.config.service import get_directory_combobox_values

        config = AppConfig(
            configurations=(),
            search_dir="/fallback/dir",
        )
        entries = get_directory_combobox_values(config)
        assert len(entries) == 1
        assert entries[0].label == "/fallback/dir"
        assert entries[0].paths == ["/fallback/dir"]
        assert entries[0].icon == "📄"

    def test_combobox_multi_folder_config_gets_group_and_path_entries(self) -> None:
        """A 2-folder config yields a 📁 group entry plus individual 📄 entries."""
        from profiles.core.config.service import get_directory_combobox_values

        cfg = _config_with_configs(
            {"station": MachineConfiguration(name="station", scan=("/a", "/b"))}
        )
        entries = get_directory_combobox_values(cfg)
        group = [e for e in entries if e.label == "station"]
        assert len(group) == 1 and group[0].icon == "📁"
        assert group[0].paths == ["/a", "/b"]
        assert sum(1 for e in entries if e.paths == ["/a"]) == 1  # 📄 entry still there

    def test_combobox_single_folder_config_gets_no_group_entry(self) -> None:
        """A 1-folder config contributes only its 📄 path entry — no duplicate group."""
        from profiles.core.config.service import get_directory_combobox_values

        cfg = _config_with_configs({"solo": MachineConfiguration(name="solo", scan=("/only",))})
        entries = get_directory_combobox_values(cfg)
        assert all(not (e.label == "solo" and e.icon == "📁") for e in entries)
        assert [e.paths for e in entries] == [["/only"]]


class TestFindConfigByName:
    """config_service.find_config_by_name."""

    def test_exact_match(self, tmp_path: Path) -> None:
        from profiles.core.config.service import find_config_by_name

        config = AppConfig(
            configurations=[
                MachineConfiguration(
                    name="Production",
                    match=MatchCriteria(hostname=["*"]),
                    scan=["/prod"],
                ),
            ],
        )
        result = find_config_by_name(config, "Production")
        assert result is not None
        assert result.name == "Production"
        assert result.scan == ("/prod",)

    def test_case_insensitive(self, tmp_path: Path) -> None:
        from profiles.core.config.service import find_config_by_name

        config = AppConfig(
            configurations=[
                MachineConfiguration(
                    name="Production",
                    match=MatchCriteria(hostname=["*"]),
                    scan=["/prod"],
                ),
            ],
        )
        result = find_config_by_name(config, "production")
        assert result is not None
        assert result.name == "Production"

    def test_no_match_returns_none(self) -> None:
        from profiles.core.config.service import find_config_by_name

        config = AppConfig(
            configurations=[
                MachineConfiguration(
                    name="base",
                    match=MatchCriteria(hostname=["*"]),
                    scan=["/base"],
                ),
            ],
        )
        result = find_config_by_name(config, "nonexistent")
        assert result is None

    def test_no_configurations(self) -> None:
        from profiles.core.config.service import find_config_by_name

        config = AppConfig()
        result = find_config_by_name(config, "anything")
        assert result is None


class TestFindActiveConfigByName:
    """config_service.find_active_config with config names."""

    def test_finds_config_by_name(self, tmp_path: Path) -> None:
        """find_active_config resolves a config display name."""
        conf = tmp_path / ".profiles"
        conf.write_text(
            "version: 1\n"
            "configs:\n"
            "  prod:\n"
            "    match:\n"
            "      hostname: [prod-host]\n"
            "    scan: [M:/prod_dir]\n"
            "  dev:\n"
            "    match:\n"
            "      hostname: [dev-host]\n"
            "    scan: [M:/dev_dir]\n",
            encoding="utf-8",
        )
        from profiles.core.config.reader import ConfigReader

        reader = ConfigReader(conf)
        config = reader.load()
        result = config_service.find_active_config(config, "prod")
        assert result is not None
        assert result.scan == ("M:/prod_dir",)


class TestAutoSelectDirectory:
    """config_service.auto_select_directory — committed selection value (#255).

    A hostname-matched multi-folder config selects its display name (the
    📁 group entry); a single-folder config selects its scan path directly.
    """

    def test_returns_scan_path_on_single_folder_match(self, tmp_path: Path) -> None:
        """A hostname-matched single-folder config selects its scan path (#255)."""
        conf = tmp_path / ".profiles"
        conf.write_text(
            "version: 1\n"
            "configs:\n"
            "  prod:\n"
            "    match:\n"
            "      hostname: [prod-host]\n"
            "    scan: [M:/prod_dir]\n",
            encoding="utf-8",
        )
        from profiles.core.config.reader import ConfigReader

        reader = ConfigReader(conf)
        config = reader.load()
        result = config_service.auto_select_directory(config, "prod-host")
        assert result == "M:/prod_dir"

    def test_returns_first_config_when_no_hostname_match(self, tmp_path: Path) -> None:
        """Falls back to the first config's scan path when hostname doesn't match."""
        conf = tmp_path / ".profiles"
        conf.write_text(
            "version: 1\n"
            "configs:\n"
            "  prod:\n"
            "    match:\n"
            "      hostname: [non-existent]\n"
            "    scan: [M:/fallback_dir]\n",
            encoding="utf-8",
        )
        from profiles.core.config.reader import ConfigReader

        reader = ConfigReader(conf)
        config = reader.load()
        result = config_service.auto_select_directory(config, "other-host")
        assert result == "M:/fallback_dir"

    def test_auto_select_returns_group_name_for_multi_folder_match(self) -> None:
        cfg = _config_with_configs({"prod": MachineConfiguration(name="prod", scan=("/a", "/b"))})
        assert config_service.auto_select_directory(cfg, "any-host") == "prod"

    def test_auto_select_returns_path_for_single_folder_match(self) -> None:
        cfg = _config_with_configs({"solo": MachineConfiguration(name="solo", scan=("/only",))})
        assert config_service.auto_select_directory(cfg, "any-host") == "/only"


class TestConfigNameFromYaml:
    """Verify the optional `name:` YAML key overrides the dict key."""

    def test_yaml_name_overrides_dict_key(self, tmp_path: Path) -> None:
        config = AppConfig(
            configurations=[
                MachineConfiguration(
                    name="Production",
                    match=MatchCriteria(hostname=["*"]),
                    scan=["/prod"],
                ),
            ],
        )
        result = config_service.find_config_by_name(config, "Production")
        assert result is not None
        assert result.name == "Production"

    def test_find_config_by_name_after_yaml_load(self, tmp_path: Path) -> None:
        """End-to-end: load a .profiles file with `name:` and verify lookup."""
        conf = tmp_path / ".profiles"
        conf.write_text(
            "version: 1\n"
            "configs:\n"
            "  prod:\n"
            "    name: Production\n"
            "    match:\n"
            "      hostname: [prod-host]\n"
            "    scan:\n"
            "      - M:/dir1\n"
            "      - M:/dir2\n",
            encoding="utf-8",
        )
        from profiles.core.config.reader import ConfigReader

        reader = ConfigReader(conf)
        config = reader.load()
        assert config.configurations[0].name == "Production"
        result = config_service.find_config_by_name(config, "Production")
        assert result is not None
        assert result.scan == ("M:/dir1", "M:/dir2")


class TestMultiPathScanDisplay:
    """Verify all scan paths are preserved in combobox entries."""

    def test_config_group_preserves_all_scan_paths(self) -> None:
        """Config group entry includes all scan paths and individual paths appear."""
        config = AppConfig(
            search_dir="/shared/path",
            configurations=[
                MachineConfiguration(
                    name="prod",
                    match=MatchCriteria(hostname=["*"]),
                    scan=["/shared/path", "/unique/path"],
                ),
            ],
        )
        entries = config_service.get_directory_combobox_values(config)
        # The config group should have BOTH scan paths
        prod_entry = next(e for e in entries if e.label == "prod")
        assert prod_entry.paths == ["/shared/path", "/unique/path"]
        assert prod_entry.icon == "📁"
        # Individual path entries for the non-search_dir path
        assert "/unique/path" in [e.label for e in entries]
        unique_entry = next(e for e in entries if e.label == "/unique/path")
        assert unique_entry.icon == "📄"
        assert unique_entry.paths == ["/unique/path"]

    def test_multiple_configs_all_paths_displayed(self) -> None:
        """Each config group shows its own scan paths, plus individual entries."""
        config = AppConfig(
            configurations=[
                MachineConfiguration(
                    name="prod",
                    match=MatchCriteria(hostname=["*"]),
                    scan=["/prod1", "/prod2"],
                ),
                MachineConfiguration(
                    name="dev",
                    match=MatchCriteria(hostname=["*"]),
                    scan=["/dev1", "/dev2"],
                ),
            ],
        )
        entries = config_service.get_directory_combobox_values(config)
        prod_entry = next(e for e in entries if e.label == "prod")
        dev_entry = next(e for e in entries if e.label == "dev")
        assert prod_entry.paths == ["/prod1", "/prod2"]
        assert dev_entry.paths == ["/dev1", "/dev2"]
        # Individual path entries also present
        labels = [e.label for e in entries]
        for p in ("/prod1", "/prod2", "/dev1", "/dev2"):
            assert p in labels


class TestChooseActiveDirectory:
    """Shared launch-time directory resolution (issue #5).

    Loading a configuration at runtime must resolve the same active
    directory a launch with that configuration would.
    """

    def test_existing_search_dir_wins(self, tmp_path: Path) -> None:
        """search_dir takes priority over any machine-config scan dir."""
        search_dir = tmp_path / "search"
        search_dir.mkdir()
        scan_dir = tmp_path / "scan"
        scan_dir.mkdir()
        config = AppConfig(
            search_dir=str(search_dir),
            configurations=[
                MachineConfiguration(name="m", scan=(str(scan_dir),)),
            ],
        )

        result = config_service.choose_active_directory(config, "any-host")

        assert result == search_dir

    def test_hostname_matched_scan_dir(self, tmp_path: Path) -> None:
        """Without search_dir, the hostname-matched config's scan dir wins."""
        scan_dir = tmp_path / "prod-scan"
        scan_dir.mkdir()
        config = AppConfig(
            configurations=[
                MachineConfiguration(
                    name="prod",
                    match=MatchCriteria(hostname=["prod-*"]),
                    scan=(str(scan_dir),),
                ),
            ],
        )

        result = config_service.choose_active_directory(config, "prod-01")

        assert result == scan_dir

    def test_no_hostname_match_falls_back_to_first_config(self, tmp_path: Path) -> None:
        """No hostname match resolves like launch: first config's scan dir."""
        scan_dir = tmp_path / "only-scan"
        scan_dir.mkdir()
        config = AppConfig(
            configurations=[
                MachineConfiguration(
                    name="only",
                    match=MatchCriteria(hostname=["other-host"]),
                    scan=(str(scan_dir),),
                ),
            ],
        )

        result = config_service.choose_active_directory(config, "this-host")

        assert result == scan_dir

    def test_skips_nonexistent_candidates_in_order(self, tmp_path: Path) -> None:
        """Non-existing scan dirs are skipped; the first existing one wins."""
        dead = tmp_path / "unmounted"
        alive = tmp_path / "mounted"
        alive.mkdir()
        config = AppConfig(
            configurations=[
                MachineConfiguration(name="m", scan=(str(dead), str(alive))),
            ],
        )

        result = config_service.choose_active_directory(config, "host")

        assert result == alive

    def test_nothing_exists_returns_none(self, tmp_path: Path) -> None:
        """No candidate exists on disk — caller picks the final fallback."""
        config = AppConfig(
            search_dir=str(tmp_path / "nope"),
            configurations=[
                MachineConfiguration(name="m", scan=(str(tmp_path / "also-nope"),)),
            ],
        )

        assert config_service.choose_active_directory(config, "host") is None

    def test_matches_launch_resolution(self, tmp_path: Path) -> None:
        """Consistency contract: same result as desktop launch selection."""
        search_dir = tmp_path / "project-a"
        search_dir.mkdir()
        config = AppConfig(search_dir=str(search_dir))

        # Desktop launch: search_dir when it exists (lifecycle.py).
        assert config_service.choose_active_directory(config, "host") == Path(search_dir)


class TestResolveSelection:
    """config_service.resolve_selection — committed value → scan roots (#255)."""

    def test_resolve_selection_group(self, tmp_path: Path) -> None:
        """A multi-folder config name resolves to the group (all scan roots)."""
        root_a = tmp_path / "a"
        root_a.mkdir()
        cfg = _config_with_configs(
            {
                "prod": MachineConfiguration(
                    name="prod",
                    scan=(str(tmp_path / "a"), str(tmp_path / "b")),
                )
            }
        )
        r = resolve_selection(cfg, "prod")
        assert r is not None
        assert (r.value, r.roots, r.config_name) == (
            "prod",
            (str(tmp_path / "a"), str(tmp_path / "b")),
            "prod",
        )
        # primary is the first EXISTING root — only "a" was created on disk.
        assert r.primary == str(root_a)

    def test_resolve_selection_is_case_insensitive(self) -> None:
        cfg = _config_with_configs({"prod": MachineConfiguration(name="prod", scan=("/a", "/b"))})
        r = resolve_selection(cfg, "PROD")
        assert r is not None
        assert r.config_name == "prod"

    def test_resolve_selection_single_folder_name_resolves_to_path(self) -> None:
        cfg = _config_with_configs({"solo": MachineConfiguration(name="solo", scan=("/only",))})
        r = resolve_selection(cfg, "solo")
        assert r is not None
        assert r.roots == ("/only",) and r.config_name is None

    def test_resolve_selection_name_with_no_scan_paths_is_none(self) -> None:
        """Name matching a config with 0 scan paths → None (fall through)."""
        cfg = _config_with_configs({"empty": MachineConfiguration(name="empty", scan=())})
        assert resolve_selection(cfg, "empty") is None

    def test_resolve_selection_unknown_name_is_treated_as_path(self, tmp_path: Path) -> None:
        r = resolve_selection(_config_with_configs({}), str(tmp_path))
        assert r is not None
        assert r.roots == (str(tmp_path),) and r.primary == str(tmp_path)
        assert r.config_name is None

    def test_resolve_selection_missing_path_primary_is_none(self) -> None:
        r = resolve_selection(_config_with_configs({}), "/definitely/missing/dir")
        assert r is not None
        assert r.roots == ("/definitely/missing/dir",) and r.primary is None

    def test_resolve_selection_empty_is_none(self) -> None:
        assert resolve_selection(_config_with_configs({}), "") is None


class TestResolveCommitPair:
    """config_service.resolve_commit_pair — the shared commit pair (#255).

    The (group name, primary path) pair every commit site applies: the
    server's startup block, the desktop launcher mirror and the scan
    route all commit through this one policy.
    """

    def test_group_commits_name_and_primary(self, tmp_path: Path) -> None:
        """A multi-folder name yields the config NAME plus its primary root."""
        root_a = tmp_path / "a"
        root_a.mkdir()  # only the first root exists — it is the primary
        cfg = _config_with_configs(
            {"prod": MachineConfiguration(name="prod", scan=(str(root_a), str(tmp_path / "b")))}
        )
        group_name, primary = resolve_commit_pair(cfg, "prod")
        assert group_name == "prod"
        assert primary == root_a

    def test_group_without_existing_root_commits_name_only(self) -> None:
        """A group whose roots are all dead still commits the name, primary None."""
        cfg = _config_with_configs({"prod": MachineConfiguration(name="prod", scan=("/g1", "/g2"))})
        group_name, primary = resolve_commit_pair(cfg, "prod")
        assert group_name == "prod"
        assert primary is None

    def test_plain_existing_path_commits_no_name(self, tmp_path: Path) -> None:
        """A plain directory commits no group name; the path is the primary."""
        group_name, primary = resolve_commit_pair(_config_with_configs({}), str(tmp_path))
        assert group_name is None
        assert primary == tmp_path

    def test_missing_path_commits_nothing(self) -> None:
        """A missing path commits neither a name nor a primary."""
        group_name, primary = resolve_commit_pair(_config_with_configs({}), "/definitely/missing")
        assert group_name is None
        assert primary is None

    def test_empty_value_commits_nothing(self) -> None:
        """An empty value commits nothing (callers keep their current state)."""
        group_name, primary = resolve_commit_pair(_config_with_configs({}), "")
        assert group_name is None
        assert primary is None

    def test_single_folder_name_commits_path_without_name(self) -> None:
        """A single-folder name behaves as a plain folder: its path, no name."""
        cfg = _config_with_configs({"solo": MachineConfiguration(name="solo", scan=("/only",))})
        group_name, primary = resolve_commit_pair(cfg, "solo")
        assert group_name is None
        assert primary is None  # /only does not exist on disk


class TestMatchCriteriaAutoSelection:
    """match.ip / match.path participate in auto-selection (issue #120).

    The IP candidate is the probed local address and the path candidates
    are the existing scan roots / ``search_dir`` / working directory.
    Both are probed lazily: only when some configuration declares the
    corresponding criterion.
    """

    @staticmethod
    def _fallback_first(existing_dir: Path) -> AppConfig:
        """First config never matches; second carries the criteria under test."""
        return AppConfig(
            configurations=[
                MachineConfiguration(
                    name="base",
                    match=MatchCriteria(hostname=("OTHER-*",)),
                    scan=(str(existing_dir),),
                ),
            ],
        )

    def test_find_configuration_by_ip(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """An ip criterion matching the local IP selects its config."""
        existing = Path("/unused-but-declared")
        config = self._fallback_first(existing)
        config.configurations.append(
            MachineConfiguration(
                name="byip",
                match=MatchCriteria(ip=["10.0.0.*"]),
                scan=(str(existing),),
            )
        )
        monkeypatch.setattr(config_service, "get_local_ip", lambda: "10.0.0.42")

        result = find_configuration_by_hostname(config, "UNMATCHED-HOST")

        assert result is not None
        assert result.name == "byip"

    def test_ip_not_probed_without_criteria(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """No config declares ip criteria — the network is never probed."""
        config = AppConfig(
            configurations=[
                MachineConfiguration(name="m", match=MatchCriteria(hostname=("H-*",))),
            ],
        )

        def _fail() -> str:
            raise AssertionError("get_local_ip must not be called without ip criteria")

        monkeypatch.setattr(config_service, "get_local_ip", _fail)

        # "H-1" matches the hostname criterion; the config has no scan
        # paths, so the committed selection is its name.
        assert config_service.auto_select_directory(config, "H-1") == "m"

    def test_ip_pattern_off_machine_falls_back(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """An ip criterion that does not match leaves the fallback config."""
        existing = Path("/unused-but-declared")
        config = self._fallback_first(existing)
        config.configurations.append(
            MachineConfiguration(
                name="byip",
                match=MatchCriteria(ip=["10.0.0.*"]),
                scan=(str(existing),),
            )
        )
        monkeypatch.setattr(config_service, "get_local_ip", lambda: "192.168.99.99")

        result = find_configuration_by_hostname(config, "UNMATCHED-HOST")

        assert result is not None
        assert result.name == "base"

    def test_auto_select_directory_by_ip(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """auto_select_directory lands on the ip-matched config's scan root."""
        scan_dir = Path("/data/by-ip")
        config = AppConfig(
            configurations=[
                MachineConfiguration(
                    name="byip",
                    match=MatchCriteria(ip=["10.0.0.*"]),
                    scan=(str(scan_dir),),
                ),
            ],
        )
        monkeypatch.setattr(config_service, "get_local_ip", lambda: "10.0.0.7")

        assert config_service.auto_select_directory(config, "UNMATCHED-HOST") == str(scan_dir)

    def test_find_configuration_by_existing_scan_path(self, tmp_path: Path) -> None:
        """A path criterion selects the config whose folder exists on disk."""
        machine_dir = tmp_path / "station-42"
        machine_dir.mkdir()
        config = self._fallback_first(machine_dir)
        config.configurations.append(
            MachineConfiguration(
                name="bypath",
                match=MatchCriteria(path=["*/station-4?"]),
                scan=(str(machine_dir),),
            )
        )

        result = find_configuration_by_hostname(config, "UNMATCHED-HOST")

        assert result is not None
        assert result.name == "bypath"

    def test_nonexistent_path_falls_back(self, tmp_path: Path) -> None:
        """A path criterion pointing nowhere never matches."""
        config = self._fallback_first(tmp_path)
        config.configurations.append(
            MachineConfiguration(
                name="bypath",
                match=MatchCriteria(path=["*/does-not-exist*"]),
                scan=(str(tmp_path / "does-not-exist"),),
            )
        )

        result = find_configuration_by_hostname(config, "UNMATCHED-HOST")

        assert result is not None
        assert result.name == "base"

    def test_find_configuration_by_working_directory(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The working directory is a path candidate (#120)."""
        config = self._fallback_first(tmp_path)
        config.search_dir = ""
        config.configurations.append(
            MachineConfiguration(
                name="cwdmatched",
                match=MatchCriteria(path=[str(tmp_path)]),
                scan=(),
            )
        )
        monkeypatch.chdir(tmp_path)

        result = find_configuration_by_hostname(config, "UNMATCHED-HOST")

        assert result is not None
        assert result.name == "cwdmatched"

    def test_find_configuration_by_search_dir(self, tmp_path: Path) -> None:
        """``search_dir`` is a path candidate when it exists."""
        search_dir = tmp_path / "search"
        search_dir.mkdir()
        config = self._fallback_first(search_dir)
        config.search_dir = str(search_dir)
        config.configurations.append(
            MachineConfiguration(
                name="bypath",
                match=MatchCriteria(path=["*/search"]),
                scan=(),
            )
        )

        result = find_configuration_by_hostname(config, "UNMATCHED-HOST")

        assert result is not None
        assert result.name == "bypath"

    def test_choose_active_directory_by_path(self, tmp_path: Path) -> None:
        """choose_active_directory resolves the path-matched config's root."""
        machine_dir = tmp_path / "station-42"
        machine_dir.mkdir()
        config = AppConfig(
            configurations=[
                MachineConfiguration(
                    name="bypath",
                    match=MatchCriteria(path=["*/station-4?"]),
                    scan=(str(machine_dir),),
                ),
            ],
        )

        assert config_service.choose_active_directory(config, "UNMATCHED-HOST") == machine_dir
