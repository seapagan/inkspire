"""Inkspire error types."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .models import ValidationResult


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


class BuildError(InkspireError):
    """Base exception for build failures."""

    def __init__(
        self,
        message: str,
        *,
        stdout: str = "",
        stderr: str = "",
        returncode: int | None = None,
        command: tuple[str, ...] = (),
        validation_result: ValidationResult | None = None,
    ) -> None:
        """Initialize the build error."""
        super().__init__(message)
        self.stdout = stdout
        self.stderr = stderr
        self.returncode = returncode
        self.command = command
        self.validation_result = validation_result


class BuildValidationError(BuildError):
    """Raised when validation blocks a build."""

    def __init__(
        self,
        message: str,
        *,
        validation_result: ValidationResult,
    ) -> None:
        """Initialize the validation-blocked build error."""
        super().__init__(message, validation_result=validation_result)


class PandocNotFoundError(BuildError):
    """Raised when Pandoc is not available on PATH."""


class PandocExecutionError(BuildError):
    """Raised when Pandoc exits with a non-zero status."""


class EpubcheckExecutionError(BuildError):
    """Raised when epubcheck exits with a non-zero status."""


__all__ = [
    "AppSettingsError",
    "BuildError",
    "BuildValidationError",
    "ConfigError",
    "EpubcheckExecutionError",
    "InkspireError",
    "PandocExecutionError",
    "PandocNotFoundError",
    "ProjectConfigError",
    "ProjectExistsError",
    "ProjectSafetyError",
    "RecentProjectsError",
    "ScaffoldError",
    "ValidationError",
]
