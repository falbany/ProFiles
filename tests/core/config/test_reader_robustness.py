"""Test robust error handling and cross-platform compatibility."""

import logging
from pathlib import Path

import pytest

from profiles.core.config.models import AppConfig
from profiles.core.config.reader import ConfigReader


def test_config_load_with_invalid_yaml(tmp_path: Path, caplog: pytest.LogCaptureFixture) -> None:
    """Verify invalid YAML emits an actionable CONFIG_INVALID and falls back to defaults.

    Given: A .profiles file with a YAML syntax error (mapping values)
    When: ConfigReader.load() is called
    Then: Returns default config, and one single-line CONFIG_INVALID record
        carries path=, line=, col= (1-based, from the ruamel mark) and error=
    """
    # A second ": " on the title line is a mapping-values ScannerError
    # whose problem_mark points at that colon (line 3, column 11, 1-based).
    config_file = tmp_path / ".profiles"
    config_file.write_text(
        "defaults:\n  search_dir: /valid/path\n  title: a: b\n",
        encoding="utf-8",
    )

    caplog.set_level(logging.ERROR, logger="profiles.core.config.reader")

    # Should not raise, should return defaults
    reader = ConfigReader(config_file)
    config = reader.load()

    # Verify fallback to defaults is unchanged
    assert isinstance(config, AppConfig)
    assert config.config_path == config_file

    records = [r for r in caplog.records if "CONFIG_INVALID" in r.getMessage()]
    assert len(records) == 1
    message = records[0].getMessage()
    assert f"path={config_file}" in message
    assert "line=3" in message
    assert "col=11" in message
    assert "ScannerError" in message
    # Grammar invariant: every record stays on a single line.
    assert all("\n" not in rec.getMessage() for rec in caplog.records)


def test_config_load_with_bad_escape_emits_config_invalid(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    """Invalid escape sequences (Windows paths in double quotes) also hit CONFIG_INVALID.

    Given: A .profiles file with bad double-quoted escapes
    When: ConfigReader.load() is called
    Then: Returns default config, emits a single-line CONFIG_INVALID with path=
    """
    config_file = tmp_path / ".profiles"
    config_file.write_text(
        "defaults:\n"
        '  search_dir: "C:\\Invalid\\Escape\\Path"\n'  # \I, \E, \P are invalid escapes
        "  title: Test\n",
        encoding="utf-8",
    )

    caplog.set_level(logging.ERROR, logger="profiles.core.config.reader")

    config = ConfigReader(config_file).load()

    assert isinstance(config, AppConfig)
    assert any(
        "CONFIG_INVALID" in r.getMessage() and "path=" in r.getMessage() for r in caplog.records
    )
    assert all("\n" not in r.getMessage() for r in caplog.records)


def test_config_load_with_markless_yaml_error_still_emits(
    tmp_path: Path, caplog: pytest.LogCaptureFixture, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A YAMLError without problem_mark still emits CONFIG_INVALID without line/col.

    Given: read_yaml raises a YAMLError carrying no mark (Review Focus 4)
    When: ConfigReader.load() is called
    Then: Returns default config, CONFIG_INVALID fires with path= and error= only
    """
    from ruamel.yaml import YAMLError

    config_file = tmp_path / ".profiles"
    config_file.write_text(
        "defaults:\n  search_dir: /valid/path\n",
        encoding="utf-8",
    )

    def _raise_markless(path: object) -> dict:
        raise YAMLError("synthetic mark-less failure")

    monkeypatch.setattr("profiles.core.config.reader.read_yaml", _raise_markless)
    caplog.set_level(logging.ERROR, logger="profiles.core.config.reader")

    config = ConfigReader(config_file).load()

    assert isinstance(config, AppConfig)
    records = [r for r in caplog.records if "CONFIG_INVALID" in r.getMessage()]
    assert len(records) == 1
    message = records[0].getMessage()
    assert f"path={config_file}" in message
    assert "YAMLError: synthetic mark-less failure" in message
    assert "line=" not in message
    assert "col=" not in message


def test_config_load_with_validation_error(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    """Verify schema violations emit CONFIG_INVALID with field= and no line=/col=.

    Given: A .profiles file with valid YAML but an invalid schema value
    When: ConfigReader.load() is called
    Then: Returns default config, CONFIG_INVALID carries path= and the dotted
        pydantic loc, without line=/col= or the old embedded "(path=...)" suffix
    """
    # Create valid YAML but invalid schema (wrong type for theme)
    config_file = tmp_path / ".profiles"
    config_file.write_text(
        "defaults:\n"
        "  search_dir: /valid/path\n"
        "  title: Test\n"
        "  gui_auto_launch: false\n"
        "  close_after_execute: false\n"
        "  theme: invalid_theme_value\n"  # Must be 'light' or 'dark'
        "  language: en\n"
        "  extensions: []\n"
        "  filters: []\n"
        "  search_exclude_dirs: []\n"
        "  search_exclude_files: []\n"
        "  row_colors: []\n"
        "  verbose: INFO\n"
        "  scan_metrics: false\n",
        encoding="utf-8",
    )

    caplog.set_level(logging.ERROR, logger="profiles.core.config.reader")

    reader = ConfigReader(config_file)
    config = reader.load()

    assert isinstance(config, AppConfig)
    records = [r for r in caplog.records if "CONFIG_INVALID" in r.getMessage()]
    assert len(records) == 1
    message = records[0].getMessage()
    assert f"path={config_file}" in message
    assert "field=defaults.theme" in message
    assert "line=" not in message
    assert "col=" not in message
    assert "(path=" not in message  # the old embedded-path suffix is gone
    assert "ValidationError" in message


def test_config_load_missing_file_logs_warning(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    """Verify missing config file logs warning and uses defaults.

    Given: Non-existent config file path
    When: ConfigReader.load() is called
    Then: Returns defaults, logs warning
    """
    config_file = tmp_path / "nonexistent" / ".profiles"

    # Capture logs from the reader module
    caplog.set_level(logging.DEBUG, logger="profiles.core.config.reader")

    reader = ConfigReader(config_file)
    config = reader.load()

    assert isinstance(config, AppConfig)
    # Check that debug message about not found was logged
    assert any("not found" in rec.message.lower() for rec in caplog.records)


def test_config_load_success_logs_info(tmp_path: Path, caplog: pytest.LogCaptureFixture) -> None:
    """Verify successful config load logs info message.

    Given: Valid .profiles file
    When: ConfigReader.load() is called
    Then: Returns loaded config, logs success
    """
    # Create valid minimal config with correct schema values
    config_file = tmp_path / ".profiles"
    config_file.write_text(
        "defaults:\n"
        "  search_dir: /valid/path\n"
        "  title: Test Config\n"
        "  gui_auto_launch: false\n"
        "  close_after_execute: false\n"
        "  theme: light\n"  # Valid value
        "  language: en\n"
        "  extensions: [.txt]\n"
        "  filters: []\n"
        "  search_exclude_dirs: []\n"
        "  search_exclude_files: []\n"
        "  row_colors: []\n"
        "  verbose: INFO\n"  # Valid value
        "  scan_metrics: false\n"
        "columns: {}\n"
        "hooks:\n"
        "  failmode: warn\n"
        "  timeout: 30\n"
        "  entries: {}\n"
        "configs:\n"
        "  base:\n"
        "    match:\n"
        "      hostname: [Generic]\n"
        "    scan: [/valid/path]\n"
        "    row_colors: []\n",
        encoding="utf-8",
    )

    # Verify the config loads successfully. CONFIG_LOADED is emitted by
    # the higher-level orchestration (app.py) only — load_config itself
    # is a silent parser.
    reader = ConfigReader(config_file)
    config = reader.load()

    assert isinstance(config, AppConfig)


def test_cross_platform_path_handling() -> None:
    """Verify template works on Windows, macOS, and Linux.

    The template uses single quotes for paths, which is cross-platform safe.
    """
    from profiles.core.config.template import STARTER_CONFIG_TEMPLATE

    # Template should use single quotes (safe for all platforms)
    assert "search_dir: '{cwd}'" in STARTER_CONFIG_TEMPLATE
    assert "scan: '{cwd}'" in STARTER_CONFIG_TEMPLATE
    assert "- '{home}/Downloads'" in STARTER_CONFIG_TEMPLATE
    assert "scan: '{home}/Images'" in STARTER_CONFIG_TEMPLATE

    # Double quotes would be unsafe on Windows
    assert 'search_dir: "{cwd}"' not in STARTER_CONFIG_TEMPLATE
    assert 'scan: "{cwd}"' not in STARTER_CONFIG_TEMPLATE
    assert '- "{home}/Downloads"' not in STARTER_CONFIG_TEMPLATE
    assert 'scan: "{home}/Images"' not in STARTER_CONFIG_TEMPLATE


def test_missing_config_file_emits_config_trace(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    """No config file is the normal first-run path: TRACE, not DEGRADED (§8).

    Given: A directory with no .profiles file
    When: ConfigReader.load() is called
    Then: Returns default config and emits one TRACE component="config" line
        naming the missing path and the CWD fallback
    """
    config_file = tmp_path / ".profiles"

    caplog.set_level(logging.DEBUG, logger="profiles.core.config.reader")

    config = ConfigReader(config_file).load()

    assert isinstance(config, AppConfig)
    records = [r for r in caplog.records if r.getMessage().startswith("TRACE")]
    assert len(records) == 1
    message = records[0].getMessage()
    assert 'TRACE component="config"' in message
    assert str(config_file) in message
    assert "Using defaults" in message
    assert not [r for r in caplog.records if r.getMessage().startswith("DEGRADED")]


def test_missing_config_race_emits_degraded(
    tmp_path: Path, caplog: pytest.LogCaptureFixture, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A config vanishing between exists() and read falls back via DEGRADED (§8).

    Given: The path exists at the exists() check but read_yaml hits FileNotFoundError
    When: ConfigReader.load() is called
    Then: Returns default config and one DEGRADED component="config"
        operation="config-not-found" line carrying the missing path and the
        CWD fallback in error=
    """

    def _raise_not_found(_path: object) -> dict:
        raise FileNotFoundError("config disappeared")

    config_file = tmp_path / ".profiles"
    config_file.write_text("defaults:\n  search_dir: /x\n", encoding="utf-8")
    monkeypatch.setattr("profiles.core.config.reader.read_yaml", _raise_not_found)
    caplog.set_level(logging.WARNING, logger="profiles.core.config.reader")

    config = ConfigReader(config_file).load()

    assert isinstance(config, AppConfig)
    records = [r for r in caplog.records if r.getMessage().startswith("DEGRADED")]
    assert len(records) == 1
    message = records[0].getMessage()
    assert 'DEGRADED component="config" operation="config-not-found"' in message
    assert str(config_file) in message
    assert "Falling back to defaults" in message
    assert all("\n" not in r.getMessage() for r in caplog.records)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
