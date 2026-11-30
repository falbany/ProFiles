"""Tests for profiles.core.config.io.yaml_io — round-trip YAML read/write."""

from __future__ import annotations

from pathlib import Path

import pytest

from profiles.core.config.io.yaml_io import (
    _is_unsafe_search_root,
    content_hash,
    find_config_file,
    is_config_file_name,
    read_yaml,
    write_text_atomic,
    write_value,
)


class TestReadYaml:
    def test_reads_mapping(self, tmp_path: Path) -> None:
        conf = tmp_path / ".profiles"
        conf.write_text("version: 1\ndefaults:\n  theme: dark\n", encoding="utf-8")
        data = read_yaml(conf)
        assert data["version"] == 1
        assert data["defaults"]["theme"] == "dark"

    def test_missing_file_raises(self, tmp_path: Path) -> None:
        with pytest.raises(FileNotFoundError):
            read_yaml(tmp_path / "nope.yaml")

    def test_invalid_yaml_raises(self, tmp_path: Path) -> None:
        conf = tmp_path / ".profiles"
        conf.write_text("defaults: [unclosed\n", encoding="utf-8")
        with pytest.raises((ValueError, Exception)):
            read_yaml(conf)


class TestWriteValue:
    def test_updates_nested_key_preserves_comment(self, tmp_path: Path) -> None:
        conf = tmp_path / ".profiles"
        conf.write_text(
            "# header comment\ndefaults:\n  theme: light  # the theme\n",
            encoding="utf-8",
        )
        write_value(conf, "defaults.theme", "dark")
        content = conf.read_text(encoding="utf-8")
        assert "theme: dark" in content
        assert "# header comment" in content
        assert "# the theme" in content

    def test_updates_boolean(self, tmp_path: Path) -> None:
        conf = tmp_path / ".profiles"
        conf.write_text("defaults:\n  scan_metrics: false\n", encoding="utf-8")
        write_value(conf, "defaults.scan_metrics", True)
        content = conf.read_text(encoding="utf-8")
        assert "scan_metrics: true" in content

    def test_missing_file_creates(self, tmp_path: Path) -> None:
        conf = tmp_path / ".profiles"
        write_value(conf, "defaults.theme", "dark")
        content = conf.read_text(encoding="utf-8")
        assert "theme: dark" in content


class TestWriteTextAtomic:
    def test_writes_content(self, tmp_path: Path) -> None:
        conf = tmp_path / ".profiles"
        write_text_atomic(conf, "version: 1\n")
        assert conf.read_text(encoding="utf-8") == "version: 1\n"

    def test_overwrites_existing_file(self, tmp_path: Path) -> None:
        conf = tmp_path / ".profiles"
        conf.write_text("old\n", encoding="utf-8")
        write_text_atomic(conf, "new\n")
        assert conf.read_text(encoding="utf-8") == "new\n"

    def test_leaves_no_temp_files_behind(self, tmp_path: Path) -> None:
        conf = tmp_path / ".profiles"
        write_text_atomic(conf, "version: 1\n")
        assert [p.name for p in tmp_path.iterdir()] == [conf.name]

    def test_no_temp_left_behind_when_replace_fails(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        conf = tmp_path / ".profiles"
        conf.write_text("original\n", encoding="utf-8")

        def failing_replace(src: object, dst: object) -> None:
            raise OSError("boom")

        monkeypatch.setattr("profiles.core.config.io.yaml_io.os.replace", failing_replace)
        with pytest.raises(OSError, match="boom"):
            write_text_atomic(conf, "new\n")
        # The target is untouched and no .tmp litter remains.
        assert conf.read_text(encoding="utf-8") == "original\n"
        assert [p.name for p in tmp_path.iterdir()] == [conf.name]

    def test_replaces_not_appends(self, tmp_path: Path) -> None:
        """The write is a replacement: shorter content shrinks the file."""
        conf = tmp_path / ".profiles"
        write_text_atomic(conf, "version: 1\nversion: 2\nversion: 3\n")
        write_text_atomic(conf, "version: 9\n")
        assert conf.read_text(encoding="utf-8") == "version: 9\n"


class TestContentHash:
    def test_is_sha256_hex_digest(self) -> None:
        import hashlib

        assert content_hash("version: 1\n") == hashlib.sha256(b"version: 1\n").hexdigest()

    def test_deterministic_and_sensitive(self) -> None:
        assert content_hash("a\n") == content_hash("a\n")
        assert content_hash("a\n") != content_hash("b\n")
        assert content_hash("a\n") != content_hash("a\r\n")


class TestFindConfigFile:
    def test_found_in_start_dir(self, tmp_path: Path) -> None:
        conf = tmp_path / ".profiles"
        conf.write_text("version: 1\n", encoding="utf-8")
        assert find_config_file(start_path=tmp_path) == conf

    def test_found_in_subdir(self, tmp_path: Path) -> None:
        conf = tmp_path / "deep" / "nested" / ".profiles"
        conf.parent.mkdir(parents=True)
        conf.write_text("version: 1\n", encoding="utf-8")
        assert find_config_file(start_path=tmp_path) == conf

    def test_yaml_fallback_found(self, tmp_path: Path) -> None:
        """The .profiles.yaml fallback is found when no primary exists."""
        conf = tmp_path / ".profiles.yaml"
        conf.write_text("version: 1\n", encoding="utf-8")
        assert find_config_file(start_path=tmp_path) == conf

    def test_yml_fallback_found(self, tmp_path: Path) -> None:
        """The .profiles.yml fallback is found when no other config exists."""
        conf = tmp_path / ".profiles.yml"
        conf.write_text("version: 1\n", encoding="utf-8")
        assert find_config_file(start_path=tmp_path) == conf

    def test_primary_beats_yaml_fallback(self, tmp_path: Path) -> None:
        """A .profiles anywhere in the tree beats a .profiles.yaml at the root."""
        (tmp_path / ".profiles.yaml").write_text("version: 1\n", encoding="utf-8")
        deep = tmp_path / "sub" / ".profiles"
        deep.parent.mkdir()
        deep.write_text("version: 1\n", encoding="utf-8")
        assert find_config_file(start_path=tmp_path) == deep

    def test_yaml_beats_yml_fallback(self, tmp_path: Path) -> None:
        """When both fallbacks exist, .profiles.yaml wins over .profiles.yml."""
        (tmp_path / ".profiles.yml").write_text("version: 1\n", encoding="utf-8")
        yaml_conf = tmp_path / "sub" / ".profiles.yaml"
        yaml_conf.parent.mkdir()
        yaml_conf.write_text("version: 1\n", encoding="utf-8")
        assert find_config_file(start_path=tmp_path) == yaml_conf

    def test_closest_to_root_wins_within_a_tier(self, tmp_path: Path) -> None:
        """Within one tier, the shallowest match wins."""
        (tmp_path / "deep" / "deeper" / ".profiles").parent.mkdir(parents=True)
        deep = tmp_path / "deep" / "deeper" / ".profiles"
        deep.write_text("version: 1\n", encoding="utf-8")
        shallow = tmp_path / "sub" / ".profiles"
        shallow.parent.mkdir()
        shallow.write_text("version: 1\n", encoding="utf-8")
        assert find_config_file(start_path=tmp_path) == shallow

    def test_not_found(self, tmp_path: Path) -> None:
        assert find_config_file(start_path=tmp_path) is None


class TestFindConfigFileWildcard:
    """Named configs (``a.profiles`` …) are found when no canonical name
    exists anywhere in the tree: ascending sort, first file launched
    (launch-from-folder request, follow-up to issue #188)."""

    def test_named_profiles_file_found(self, tmp_path: Path) -> None:
        conf = tmp_path / "a.profiles"
        conf.write_text("version: 1\n", encoding="utf-8")
        assert find_config_file(start_path=tmp_path) == conf

    def test_uppercase_extension_config_found(self, tmp_path: Path) -> None:
        """``BACKUP.PROFILES`` is discovered: the wildcard gate is
        case-insensitive, matching the save-as whitelist (#214)."""
        conf = tmp_path / "BACKUP.PROFILES"
        conf.write_text("version: 1\n", encoding="utf-8")
        assert find_config_file(start_path=tmp_path) == conf

    def test_is_config_file_name_is_case_insensitive(self) -> None:
        """The shared predicate re-accepts every case the save-as writes (#214)."""
        assert is_config_file_name("BACKUP.PROFILES")
        assert is_config_file_name("MyConfig.Profiles.YAML")
        assert is_config_file_name("station.PROFILES.yml")
        assert is_config_file_name(".PROFILES")
        assert not is_config_file_name("profile.txt")
        assert not is_config_file_name("profiles")
        assert not is_config_file_name("")

    def test_ascending_sort_picks_first_match(self, tmp_path: Path) -> None:
        """Several named configs in one folder: alphabetically first wins."""
        (tmp_path / "b.profiles").write_text("version: 1\n", encoding="utf-8")
        (tmp_path / "a.profiles").write_text("version: 1\n", encoding="utf-8")
        (tmp_path / "c.profiles").write_text("version: 1\n", encoding="utf-8")
        assert find_config_file(start_path=tmp_path) == tmp_path / "a.profiles"

    def test_canonical_yaml_still_beats_named_profiles(self, tmp_path: Path) -> None:
        """The canonical fallback tier keeps precedence over named configs."""
        (tmp_path / "a.profiles").write_text("version: 1\n", encoding="utf-8")
        yaml_conf = tmp_path / ".profiles.yaml"
        yaml_conf.write_text("version: 1\n", encoding="utf-8")
        assert find_config_file(start_path=tmp_path) == yaml_conf

    def test_canonical_primary_in_subdir_beats_named_at_root(self, tmp_path: Path) -> None:
        """A canonical .profiles anywhere beats a named config anywhere."""
        (tmp_path / "z.profiles").write_text("version: 1\n", encoding="utf-8")
        deep = tmp_path / "sub" / ".profiles"
        deep.parent.mkdir()
        deep.write_text("version: 1\n", encoding="utf-8")
        assert find_config_file(start_path=tmp_path) == deep

    def test_named_yaml_variant_found(self, tmp_path: Path) -> None:
        conf = tmp_path / "backup.profiles.yaml"
        conf.write_text("version: 1\n", encoding="utf-8")
        assert find_config_file(start_path=tmp_path) == conf

    def test_shallowest_named_config_wins_over_alphabetical(self, tmp_path: Path) -> None:
        """Tier order comes first: a root-level match beats a deeper
        alphabetically-earlier one."""
        (tmp_path / "m.profiles").write_text("version: 1\n", encoding="utf-8")
        deep = tmp_path / "sub" / "a.profiles"
        deep.parent.mkdir()
        deep.write_text("version: 1\n", encoding="utf-8")
        assert find_config_file(start_path=tmp_path) == tmp_path / "m.profiles"

    def test_non_config_files_are_ignored(self, tmp_path: Path) -> None:
        (tmp_path / "notes.txt").write_text("nope", encoding="utf-8")
        (tmp_path / "profiles_backup").write_text("nope", encoding="utf-8")
        (tmp_path / "a.profiles.txt").write_text("nope", encoding="utf-8")
        assert find_config_file(start_path=tmp_path) is None

    def test_respects_max_depth(self, tmp_path: Path) -> None:
        deep = tmp_path / "l1" / "l2" / "l3" / "a.profiles"
        deep.parent.mkdir(parents=True)
        deep.write_text("version: 1\n", encoding="utf-8")
        assert find_config_file(start_path=tmp_path, max_depth=2) is None
        assert find_config_file(start_path=tmp_path, max_depth=3) == deep


class TestFilesystemRootGuard:
    """find_config_file must never walk the filesystem root as a search root.

    Briefcase bundles launch with ``CWD=/``; a depth-N subtree scan from
    there walks the entire disk (observed as a multi-minute stall in the
    bundled app before any window opens).
    """

    def test_root_predicate_flags_filesystem_roots(self) -> None:
        assert _is_unsafe_search_root(Path("/")) is True
        assert _is_unsafe_search_root(Path.home()) is False
        assert _is_unsafe_search_root(Path("/Users")) is False

    def test_find_config_file_never_scans_filesystem_root(self) -> None:
        """A root start path yields no config immediately — no disk walk."""
        assert find_config_file(start_path=Path("/")) is None
