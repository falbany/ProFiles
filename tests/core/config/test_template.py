"""Tests for profiles.core.config.template — YAML starter template."""

from __future__ import annotations

import re

import yaml

from profiles.core.config.matcher import select_active_configuration
from profiles.core.config.reader import ConfigReader
from profiles.core.config.schema import AppConfigYaml
from profiles.core.config.template import STARTER_CONFIG_TEMPLATE, render_starter_template


def _render(home: str = "/home/tester") -> str:
    """Render the starter with fixed test paths."""
    return render_starter_template(cwd="/tmp", home=home)


def _uncommented_configs() -> str:
    """Return the generated ``configs:`` block with one ``# `` removed."""
    body = _render()
    start = body.index("configs:")
    end = body.index("# =====", start)
    return re.sub(r"(?m)^(\s*)# ", r"\1", body[start:end])


class TestStarterTemplate:
    def test_is_yaml(self) -> None:
        body = _render()
        assert "version: 1" in body
        assert "defaults:" in body
        assert "configs:" in body

    def test_has_cwd_placeholder(self) -> None:
        assert "{cwd}" in STARTER_CONFIG_TEMPLATE

    def test_formats_cwd(self) -> None:
        body = render_starter_template(cwd="/my/dir", home="/home/tester")
        assert "/my/dir" in body

    def test_has_home_placeholder(self) -> None:
        assert "{home}" in STARTER_CONFIG_TEMPLATE

    def test_formats_home(self) -> None:
        body = _render(home="/my/home")
        assert "/my/home/Downloads" in body

    def test_escapes_apostrophes_in_placeholders(self) -> None:
        body = render_starter_template(cwd="/work/O'Brien", home="/home/O'Brien")
        assert "O''Brien" in body

    def test_rendered_template_has_no_unresolved_placeholders(self) -> None:
        body = _render()
        assert "{cwd}" not in body
        assert "{home}" not in body

    def test_template_has_no_recursive_search(self) -> None:
        """``recursive_search`` is deprecated (#240): the starter no longer ships it."""
        assert "recursive_search" not in STARTER_CONFIG_TEMPLATE


class TestStarterTemplateWorkflowKeys:
    def test_hooks_examples_use_command_and_message(self) -> None:
        """The starter hooks section documents command:/message: (no content:)."""
        body = _render()
        assert "command:" in body
        assert "message:" in body
        assert "content:" not in body

    def test_hooks_step_tokens_documented(self) -> None:
        """The token docs list {command}/{message}, not {content}."""
        body = _render()
        assert "{command}" in body
        assert "{message}" in body
        assert "{content}" not in body

    def test_output_capture_documented(self) -> None:
        """The starter template documents the output key and {output} token."""
        body = _render()
        assert "output:" in body
        assert "{output}" in body

    def test_commented_examples_validate_against_schema(self) -> None:
        """Uncommenting the example entries yields schema-valid steps."""
        body = _render()
        block = body[body.index("hooks:") : body.index("# =====", body.index("hooks:"))]
        uncommented = re.sub(r"(?m)^(\s*)# ", r"\1", block)
        doc = yaml.safe_load(uncommented)
        schema = AppConfigYaml.model_validate(doc)
        patterns = list(schema.hooks.entries.keys())
        assert patterns == ["*.mttl", ".pdf", "report_?.docx"]
        for steps in schema.hooks.entries.values():
            for step in steps:
                if step.action == "notify":
                    assert step.message
                else:
                    assert step.command


class TestStarterTemplateRecipes:
    def test_recipes_uncomment_to_valid_schema(self) -> None:
        doc = yaml.safe_load(_uncommented_configs())
        schema = AppConfigYaml.model_validate(doc)
        assert list(schema.configs) == ["base", "downloads", "user_folders", "dev", "production"]
        assert schema.configs["base"].match.hostname == []
        assert schema.configs["user_folders"].max_search_depth == 2
        assert schema.configs["production"].scan == [
            "Z:/Projects/Engineering",
            "Z:/Projects/Shared",
        ]

    def test_production_regexes_keep_single_backslash(self) -> None:
        schema = AppConfigYaml.model_validate(yaml.safe_load(_uncommented_configs()))
        assert schema.configs["production"].match.hostname == [
            "COMPUTER-1",
            r"re:^WS-\d+$",
        ]
        assert schema.configs["production"].match.ip == [
            "172.16.40.*",
            r"re:^10\.0\.\d+\.\d+$",
        ]

    def test_production_wins_over_base_for_its_hostname(self) -> None:
        config = ConfigReader.from_content(_uncommented_configs())
        selected = select_active_configuration(config, "COMPUTER-1", "", "")
        assert selected is not None
        assert selected.name == "production"

    def test_user_folders_is_active_by_default(self) -> None:
        config = ConfigReader.from_content(_render())
        assert [c.name for c in config.configurations] == ["base", "user_folders"]
        assert config.configurations[1].scan == (
            "/home/tester/Downloads",
            "/home/tester/Desktop",
            "/home/tester/Documents",
        )

    def test_unmatched_machine_falls_back_to_base(self) -> None:
        config = ConfigReader.from_content(_uncommented_configs())
        selected = select_active_configuration(config, "OTHER-MACHINE", "", "")
        assert selected is not None
        assert selected.name == "base"


class TestStarterTemplateColumnDefaults:
    """The starter ships Size + Modified columns; Type/Version leave them (#227)."""

    def test_ships_size_and_modified_keywords(self) -> None:
        """Default columns use the size and modified attribute keywords."""
        body = _render()
        assert "match: size" in body
        assert "match: modified" in body

    def test_type_and_version_regex_columns_removed(self) -> None:
        """The legacy Type/Version regexes are gone from the defaults."""
        body = _render()
        assert "(PRO|ENG|DEV|TMP|DEBUG)" not in body
        assert "[-_]V(" not in body

    def test_path_column_uses_keyword(self) -> None:
        """Path switches to the path keyword, dropping the parent-dir regex."""
        body = _render()
        assert "match: path" in body
        assert "match: '(.+" not in body

    def test_keyword_table_documents_new_keywords(self) -> None:
        """The built-in keyword table covers size/modified/created/path rows."""
        body = _render()
        start = body.index('Built-in "match" keywords:')
        end = body.index("# ====", start)
        table = body[start:end]
        assert "size" in table
        assert "size_bytes" in table
        assert "modified" in table
        assert "created" in table
        assert "path" in table

    def test_keyword_table_keeps_version_and_type(self) -> None:
        """version/type stay documented as available-but-not-default keywords."""
        body = _render()
        start = body.index('Built-in "match" keywords:')
        end = body.index("# ====", start)
        table = body[start:end]
        assert "version" in table
        assert "type" in table

    def test_modified_column_documents_strftime_transform(self) -> None:
        """The Modified column notes that transform accepts a strftime pattern."""
        body = _render()
        assert "strftime" in body

    def test_rendered_columns_parse_exactly(self) -> None:
        """The rendered template parses; column keys are exactly the new set."""
        config = ConfigReader.from_content(_render())
        assert list(config.columns) == ["File", "Path", "FileName", "Size", "Modified"]
        assert config.column_names == ("File", "Path", "FileName", "Size", "Modified")
        assert config.columns["Path"].match == "path"
        assert config.columns["Path"].default == "."
        assert config.columns["Path"].width == 200
        assert config.columns["Path"].stretch is False
        assert config.columns["Size"].match == "size"
        assert config.columns["Size"].width == 110
        assert config.columns["Size"].stretch is False
        assert config.columns["Modified"].match == "modified"
        assert config.columns["Modified"].width == 150
        assert config.columns["Modified"].stretch is False
