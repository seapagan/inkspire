"""Inkspire error types."""

from __future__ import annotations


class InkspireError(Exception):
    """Base exception for Inkspire."""


class ConfigError(InkspireError):
    """Base exception for configuration failures."""


class ProjectConfigError(ConfigError):
    """Raised when project configuration is invalid or unreadable."""


class AppSettingsError(ConfigError):
    """Raised when application settings cannot be loaded or saved."""


class ScaffoldError(InkspireError):
    """Raised when project scaffolding fails."""


class ProjectExistsError(ScaffoldError):
    """Raised when a scaffold target already exists and is not empty."""


class ProjectSafetyError(ScaffoldError):
    """Raised when a scaffold target is unsafe to use."""


class RecentProjectsError(InkspireError):
    """Raised when recent-project persistence fails."""


class ValidationError(InkspireError):
    """Raised when validation infrastructure fails unexpectedly."""


__all__ = [
    "AppSettingsError",
    "ConfigError",
    "InkspireError",
    "ProjectConfigError",
    "ProjectExistsError",
    "ProjectSafetyError",
    "RecentProjectsError",
    "ScaffoldError",
    "ValidationError",
]
