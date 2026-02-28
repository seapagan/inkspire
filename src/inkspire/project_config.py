"""Project configuration for Inkspire workspaces."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import ClassVar, NoReturn

from simple_toml_settings import TOMLSettings
from simple_toml_settings.exceptions import (
    SettingsMutuallyExclusiveError,
    SettingsNotFoundError,
    SettingsSchemaError,
)

from .app_settings import APP_NAME
from .errors import ProjectConfigError

PROJECT_CONFIG_NAME = "inkspire.toml"
PROJECT_SCHEMA_VERSION = "1"
MIN_CHAPTER_LEVEL = 1
MAX_CHAPTER_LEVEL = 6
PROJECT_CONFIG_IGNORED_ATTRS = frozenset(
    {
        "_instances",
        "app_name",
        "settings_folder",
        "settings_file_name",
        "settings_path",
        "auto_create",
        "local_file",
        "flat_config",
        "use_section_header",
        "xdg_config",
        "allow_missing_file",
        "strict_get",
        "config_path",
        "project_root",
    }
)


def _default_build_config() -> dict[str, object]:
    return {
        "output_dir": "dist",
        "toc": True,
        "chapter_level": 1,
    }


@dataclass
class InkspireProjectConfig(TOMLSettings):
    """Persisted per-project configuration."""

    title: str = "My Book"
    author: str = "Author Name"
    language: str = "en-GB"
    rights: str = ""
    manuscript_dir: str = "manuscript"
    cover_image: str = ""
    css: str = "epub.css"
    build: dict[str, object] = field(default_factory=_default_build_config)
    schema_version: str = PROJECT_SCHEMA_VERSION

    _ignored_attrs: ClassVar[frozenset[str]] = PROJECT_CONFIG_IGNORED_ATTRS

    config_path: Path | None = None
    project_root: Path | None = None


def _wrap_config_error(exc: Exception) -> ProjectConfigError:
    if isinstance(
        exc,
        (
            SettingsMutuallyExclusiveError,
            SettingsNotFoundError,
            SettingsSchemaError,
            ValueError,
        ),
    ):
        return ProjectConfigError(str(exc))
    return ProjectConfigError("Unexpected project configuration error")


def _normalize_project_root(path: Path) -> Path:
    return path.expanduser().resolve()


def _raise_project_config_error(message: str) -> NoReturn:
    raise ProjectConfigError(message)


def _validate_non_empty_field(value: str, field_name: str) -> None:
    if not value.strip():
        message = f"{field_name} must not be empty."
        _raise_project_config_error(message)


def _validate_relative_field(value: str, field_name: str) -> None:
    _validate_non_empty_field(value, field_name)
    if Path(value).is_absolute():
        message = f"{field_name} must be a relative path."
        _raise_project_config_error(message)


def _validate_optional_relative_field(value: str, field_name: str) -> None:
    if value and Path(value).is_absolute():
        message = f"{field_name} must be a relative path if set."
        _raise_project_config_error(message)


def _validate_build_config(build: dict[str, object]) -> None:
    output_dir = build.get("output_dir")
    toc = build.get("toc")
    chapter_level = build.get("chapter_level")

    if not isinstance(output_dir, str) or not output_dir.strip():
        message = "build.output_dir must be a non-empty string."
        _raise_project_config_error(message)
    if Path(output_dir).is_absolute():
        message = "build.output_dir must be a relative path."
        _raise_project_config_error(message)
    if not isinstance(toc, bool):
        message = "build.toc must be a boolean."
        _raise_project_config_error(message)
    if not isinstance(chapter_level, int):
        message = "build.chapter_level must be an integer."
        _raise_project_config_error(message)
    chapter_level_int = int(chapter_level)
    if (
        chapter_level_int < MIN_CHAPTER_LEVEL
        or chapter_level_int > MAX_CHAPTER_LEVEL
    ):
        message = (
            f"build.chapter_level must be between "
            f"{MIN_CHAPTER_LEVEL} and {MAX_CHAPTER_LEVEL}."
        )
        _raise_project_config_error(message)


def _build_project_config(
    project_root: Path,
    *,
    allow_missing_file: bool,
) -> InkspireProjectConfig:
    normalized_root = _normalize_project_root(project_root)
    config = InkspireProjectConfig(
        APP_NAME,
        settings_path=normalized_root,
        settings_file_name=PROJECT_CONFIG_NAME,
        use_section_header=False,
        auto_create=False,
        allow_missing_file=allow_missing_file,
        schema_version=PROJECT_SCHEMA_VERSION,
    )
    config.project_root = normalized_root
    config.config_path = normalized_root / PROJECT_CONFIG_NAME
    return config


def validate_project_config(config: InkspireProjectConfig) -> None:
    """Validate the loaded project configuration."""
    _validate_non_empty_field(config.title, "title")
    _validate_non_empty_field(config.author, "author")
    _validate_relative_field(config.manuscript_dir, "manuscript_dir")
    _validate_relative_field(config.css, "css")
    _validate_optional_relative_field(config.cover_image, "cover_image")
    if not isinstance(config.build, dict):
        message = "build must be a TOML table."
        _raise_project_config_error(message)
    _validate_build_config(config.build)


def create_project_config(
    project_root: Path,
    **overrides: str | dict[str, object],
) -> InkspireProjectConfig:
    """Create an in-memory project config ready to be saved."""
    try:
        config = _build_project_config(project_root, allow_missing_file=True)
        for key, value in overrides.items():
            if not hasattr(config, key):
                message = f"Unknown project config field: {key}"
                _raise_project_config_error(message)
            setattr(config, key, value)
        validate_project_config(config)
    except Exception as exc:  # pragma: no cover - defensive wrapper
        if isinstance(exc, ProjectConfigError):
            raise
        raise _wrap_config_error(exc) from exc
    else:
        return config


def load_project_config(project_root: Path) -> InkspireProjectConfig:
    """Load a project config from a project root."""
    try:
        config = _build_project_config(project_root, allow_missing_file=False)
        validate_project_config(config)
    except Exception as exc:  # pragma: no cover - defensive wrapper
        if isinstance(exc, ProjectConfigError):
            raise
        raise _wrap_config_error(exc) from exc
    else:
        return config


def load_project_config_from_file(config_path: Path) -> InkspireProjectConfig:
    """Load a project config from an explicit file path."""
    normalized_path = config_path.expanduser().resolve()
    if normalized_path.is_dir():
        message = "Project config path must be a file."
        _raise_project_config_error(message)
    if normalized_path.name != PROJECT_CONFIG_NAME:
        message = f"Project config file must be named {PROJECT_CONFIG_NAME}."
        _raise_project_config_error(message)
    return load_project_config(normalized_path.parent)


def save_project_config(config: InkspireProjectConfig) -> None:
    """Persist project configuration."""
    try:
        validate_project_config(config)
        config.save()
    except Exception as exc:  # pragma: no cover - defensive wrapper
        if isinstance(exc, ProjectConfigError):
            raise
        raise _wrap_config_error(exc) from exc


def project_config_exists(project_root: Path) -> bool:
    """Return whether a project config exists at the given root."""
    project_root_path = _normalize_project_root(project_root)
    return (project_root_path / PROJECT_CONFIG_NAME).exists()


__all__ = [
    "PROJECT_CONFIG_IGNORED_ATTRS",
    "PROJECT_CONFIG_NAME",
    "PROJECT_SCHEMA_VERSION",
    "InkspireProjectConfig",
    "create_project_config",
    "load_project_config",
    "load_project_config_from_file",
    "project_config_exists",
    "save_project_config",
    "validate_project_config",
]
