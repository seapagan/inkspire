"""Application-level settings for Inkspire."""

from __future__ import annotations

from dataclasses import dataclass, field

from simple_toml_settings import TOMLSettings
from simple_toml_settings.exceptions import (
    SettingsMutuallyExclusiveError,
    SettingsNotFoundError,
    SettingsSchemaError,
)

from .errors import AppSettingsError

APP_NAME = "inkspire"
APP_SCHEMA_VERSION = "1"


@dataclass
class InkspireAppSettings(TOMLSettings):
    """Persisted application settings."""

    recent_projects: list[str] = field(default_factory=list)
    schema_version: str = APP_SCHEMA_VERSION


def _wrap_settings_error(exc: Exception) -> AppSettingsError:
    """Translate simple-toml-settings errors into Inkspire errors."""
    if isinstance(
        exc,
        (
            SettingsMutuallyExclusiveError,
            SettingsNotFoundError,
            SettingsSchemaError,
            ValueError,
        ),
    ):
        return AppSettingsError(str(exc))
    return AppSettingsError("Unexpected application settings error")


def _reset_app_settings_cache() -> None:
    """Clear the singleton cache for tests and isolated reloads."""
    instances = TOMLSettings.__dict__.get("_instances")
    if isinstance(instances, dict):
        instances.pop((InkspireAppSettings, APP_NAME), None)


def get_app_settings() -> InkspireAppSettings:
    """Return the singleton application settings instance."""
    try:
        return InkspireAppSettings.get_instance(
            APP_NAME,
            xdg_config=True,
            schema_version=APP_SCHEMA_VERSION,
        )
    except Exception as exc:  # pragma: no cover - defensive wrapper
        raise _wrap_settings_error(exc) from exc


def load_app_settings() -> InkspireAppSettings:
    """Load and return application settings."""
    return get_app_settings()


def save_app_settings(settings: InkspireAppSettings) -> None:
    """Persist application settings."""
    try:
        settings.save()
    except Exception as exc:  # pragma: no cover - defensive wrapper
        raise _wrap_settings_error(exc) from exc


__all__ = [
    "APP_NAME",
    "APP_SCHEMA_VERSION",
    "InkspireAppSettings",
    "get_app_settings",
    "load_app_settings",
    "save_app_settings",
]
