"""``ConfigReader`` — parses a ``.profiles`` file into an :class:`AppConfig`.

Composes the YAML I/O, validator, inheritance resolver, and schema models
to produce the resolved :class:`AppConfig` consumed by the rest of the app.
"""

from __future__ import annotations

import logging
from pathlib import Path

from pydantic import ValidationError

from profiles.core.config.inheritance import resolve_configs
from profiles.core.config.io.yaml_io import find_config_file as _find_config_file
from profiles.core.config.io.yaml_io import read_yaml, read_yaml_text
from profiles.core.config.models import (
    AppConfig,
    ColumnConfiguration,
    MachineConfiguration,
    MatchCriteria,
    WorkflowStep,
)
from profiles.core.config.schema import AppConfigYaml
from profiles.core.config.service import (
    find_configuration_by_hostname as _find_configuration_by_hostname,
)
from profiles.core.config.validator import validate
from profiles.core.telemetry import events

_DEFAULT_FILE_COLUMN_WIDTH = 600
_DEFAULT_COLUMN_WIDTH = 150

_LOGGER = logging.getLogger(__name__)


class ConfigReader:
    """Reads and parses the ``.profiles`` configuration file.

    Usage::

        reader = ConfigReader("conf/.profiles")
        config = reader.load()
    """

    def __init__(self, config_path: Path | str) -> None:
        self._config_path = Path(config_path)

    @property
    def config_path(self) -> Path:
        """Path to the configuration file."""
        return self._config_path

    @staticmethod
    def find_config_file(start_path: Path | None = None, max_depth: int = 5) -> Path | None:
        """Locate ``.profiles`` (or ``.profiles.yaml`` fallback) in the CWD subtree."""
        return _find_config_file(start_path, max_depth)

    def find_configuration_by_hostname(
        self,
        hostname: str,
        config: AppConfig | None = None,
    ) -> MachineConfiguration | None:
        """Find the machine configuration matching *hostname*."""
        if config is None:
            config = self.load()
        return _find_configuration_by_hostname(config, hostname)

    @classmethod
    def from_content(cls, text: str, *, display_name: str = "<dropped config>") -> AppConfig:
        """Parse configuration *text* in memory, strictly.

        In-memory counterpart of :meth:`load` for dropped configuration
        files. Unlike :meth:`load`, this never falls back to defaults and
        never touches the disk: content that cannot be parsed or
        validated raises :class:`ValueError` so the caller can report the
        problem and keep the previously active configuration.

        Args:
            text: Raw YAML configuration content.
            display_name: Human-readable file name for error messages.

        Returns:
            The parsed :class:`AppConfig` (no ``config_path`` — it came
            from content, not a file).

        Raises:
            ValueError: If *text* is empty, invalid YAML, or violates the
                configuration schema.
        """
        try:
            raw = read_yaml_text(text)
            if not raw:
                raise ValueError("configuration file is empty")
            validate(raw)
            schema = AppConfigYaml.model_validate(raw)
            config = AppConfig()
            # A throwaway reader bound to a <memory> sentinel: the apply
            # helpers are instance methods but never read instance state
            # (verified: none reference ``_config_path``), and no step
            # touches the disk.
            reader = cls(Path("<memory>"))
            reader._apply_defaults(config, schema)
            reader._apply_columns(config, schema)
            reader._apply_hooks(config, schema)
            config.configurations = reader._build_configurations(schema)
            reader._build_column_configs(config)
            return config
        except ValueError as exc:
            raise ValueError(f"Invalid dropped configuration ({display_name}): {exc}") from exc
        except Exception as exc:
            raise ValueError(
                f"Invalid dropped configuration ({display_name}): {type(exc).__name__}: {exc}"
            ) from exc

    def load(self) -> AppConfig:
        """Load and parse the configuration file.

        Returns an :class:`AppConfig` with default values when the file
        does not exist or contains errors. Logs warnings for any issues.
        """
        logger = logging.getLogger(__name__)
        config = AppConfig(config_path=self._config_path)

        # No config file exists — use defaults
        if not self._config_path.exists():
            events.trace(
                logger,
                component="config",
                message=(
                    f"Configuration file not found: {self._config_path}. "
                    f"Using defaults from current working directory: {Path.cwd()}"
                ),
            )
            self._build_column_configs(config)
            return config

        try:
            raw = read_yaml(self._config_path)
        except FileNotFoundError:
            events.degraded(
                logger,
                component="config",
                operation="config-not-found",
                error=(
                    f"Configuration file not found: {self._config_path}. "
                    f"Falling back to defaults from {Path.cwd()}"
                ),
            )
            self._build_column_configs(config)
            return config
        except Exception as e:
            # Catch ALL YAML parsing errors (escape chars, syntax errors,
            # etc.) as one single-line structured event; the fallback to
            # defaults is unchanged. ruamel syntax errors carry a
            # ``problem_mark`` (0-based) — surface it 1-based when
            # present; mark-less errors simply omit line/col (#268 §3).
            mark = getattr(e, "problem_mark", None)
            mark_line = getattr(mark, "line", None)
            mark_col = getattr(mark, "column", None)
            events.config_invalid(
                logger,
                path=str(self._config_path),
                error=f"{type(e).__name__}: {e}",
                line=mark_line + 1 if mark_line is not None else None,
                col=mark_col + 1 if mark_col is not None else None,
            )
            self._build_column_configs(config)
            return config

        try:
            validate(raw)
            schema = AppConfigYaml.model_validate(raw)
            self._apply_defaults(config, schema)
            self._apply_columns(config, schema)
            self._apply_hooks(config, schema)
            config.configurations = self._build_configurations(schema)
        except Exception as e:
            # Catch validation/schema errors — name the offending field
            # from the pydantic loc when a single error is available
            # (multiple errors or no loc simply omit field=).
            field = None
            if isinstance(e, ValidationError):
                found = e.errors()
                if len(found) == 1:
                    field = ".".join(str(part) for part in found[0].get("loc", ())) or None
            events.config_invalid(
                logger,
                path=str(self._config_path),
                error=f"{type(e).__name__}: {e}",
                field=field,
            )
            self._build_column_configs(config)
            return config

        return config

    def _apply_defaults(self, config: AppConfig, schema: AppConfigYaml) -> None:
        """Populate *config* from ``schema.defaults``."""
        d = schema.defaults
        config.title = d.title
        config.gui_auto_launch = d.gui_auto_launch
        config.close_after_execute = d.close_after_execute
        config.theme = d.theme
        config.language = d.language
        config.search_dir = d.search_dir
        config.extensions = tuple(d.extensions)
        config.filters = tuple(d.filters)
        config.search_exclude_dirs = tuple(d.search_exclude_dirs)
        config.search_exclude_files = tuple(d.search_exclude_files)
        config.row_colors = tuple((rc.pattern, rc.color) for rc in d.row_colors)
        config.verbose = d.verbose
        config.scan_metrics = d.scan_metrics
        config.max_search_depth = d.max_search_depth

    def _apply_columns(self, config: AppConfig, schema: AppConfigYaml) -> None:
        """Populate *config* from ``schema.columns``."""
        for name, col in schema.columns.items():
            config.columns[name] = ColumnConfiguration(
                name=col.name or name,
                width=col.width,
                stretch=col.stretch,
                match=col.match,
                transform=col.transform,
                priority=col.priority,
                default=col.default,
            )
        self._build_column_configs(config)

    def _apply_hooks(self, config: AppConfig, schema: AppConfigYaml) -> None:
        """Populate *config* from ``schema.hooks``."""
        logger = logging.getLogger(__name__)
        config.launch_hook_failmode = schema.hooks.failmode
        config.launch_hook_timeout = schema.hooks.timeout
        for pattern, entries in schema.hooks.entries.items():
            steps: list[WorkflowStep] = []
            for entry in entries:
                if entry.action == "notify" and entry.command:
                    events.trace(
                        logger,
                        component="config",
                        message=f"hooks entry '{pattern}': 'command' is ignored on a 'notify' step",
                    )
                steps.append(
                    WorkflowStep(
                        action=entry.action,
                        command=entry.command,
                        message=entry.message,
                        ask=entry.ask,
                        wait=entry.wait,
                        on_failure=entry.on_failure,
                        timeout=entry.timeout,
                        if_=entry.if_,
                        output=entry.output,
                        phase=entry.phase,
                    )
                )
            config.launch_hooks[pattern] = tuple(steps)

    def _build_configurations(self, schema: AppConfigYaml) -> list[MachineConfiguration]:
        """Resolve inheritance and build the resolved machine list."""
        resolved = resolve_configs(schema)
        return [
            MachineConfiguration(
                name=m.name or name,
                match=MatchCriteria(
                    hostname=tuple(m.match.hostname),
                    ip=tuple(m.match.ip),
                    path=tuple(m.match.path),
                ),
                scan=tuple(m.scan),
                # resolve_configs fills these optional schema fields; the
                # ``or ()`` keeps the declared Optional honest at the seam.
                extensions=tuple(m.extensions or ()),
                filters=tuple(m.filters or ()),
                row_colors=tuple((rc.pattern, rc.color) for rc in m.row_colors or ()),
                search_exclude_files=tuple(m.search_exclude_files or ()),
                max_search_depth=m.max_search_depth,
                search_exclude_dirs=tuple(m.search_exclude_dirs or ()),
            )
            for name, m in resolved.items()
        ]

    @staticmethod
    def _build_column_configs(config: AppConfig) -> None:
        """Materialise ``column_names`` / ``column_widths`` from ``config.columns``.

        Also builds ``column_stretches`` (Treeview stretch behavior) and
        ``column_headers`` (friendly display names from ``name``, falling back
        to the column key).
        """
        if config.columns:
            has_file_column = "File" in config.columns
            column_list = ["File"]
            if has_file_column:
                column_list.extend(name for name in config.columns if name != "File")
            else:
                column_list.extend(config.columns.keys())

            config.column_names = tuple(column_list)
            config.column_widths = tuple(
                config.columns[name].width
                if name in config.columns
                else (_DEFAULT_FILE_COLUMN_WIDTH if name == "File" else _DEFAULT_COLUMN_WIDTH)
                for name in column_list
            )
            config.column_stretches = tuple(
                config.columns[name].stretch if name in config.columns else False
                for name in column_list
            )
            config.column_headers = tuple(
                config.columns[name].name or name if name in config.columns else name
                for name in column_list
            )
        else:
            config.column_names = ("File",)
            config.column_widths = (_DEFAULT_FILE_COLUMN_WIDTH,)
            config.column_stretches = (False,)
            config.column_headers = ("File",)


__all__ = ["ConfigReader"]
