"""Shared domain models for discovery, validation, and builds."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from pathlib import Path


class ValidationSeverity(str, Enum):
    """Severity levels for validation issues."""

    ERROR = "error"
    WARNING = "warning"


class BuildFormat(str, Enum):
    """Supported build output formats."""

    EPUB = "epub"
    PDF = "pdf"


@dataclass
class ChapterInfo:
    """Discovered chapter metadata for a flat-file manuscript."""

    number: int
    slug: str
    path: Path
    relative_path: Path
    layout: str = "flat"
    title: str | None = None


@dataclass(frozen=True)
class ValidationIssue:
    """A single validation issue."""

    severity: ValidationSeverity
    code: str
    message: str
    path: Path | None = None
    line_number: int | None = None
    chapter_number: int | None = None


@dataclass
class ValidationResult:
    """Structured validation result."""

    project_root: Path
    manuscript_root: Path
    chapters: list[ChapterInfo] = field(default_factory=list)
    issues: list[ValidationIssue] = field(default_factory=list)

    @property
    def errors(self) -> list[ValidationIssue]:
        """Return all error-level issues."""
        return [
            issue
            for issue in self.issues
            if issue.severity is ValidationSeverity.ERROR
        ]

    @property
    def warnings(self) -> list[ValidationIssue]:
        """Return all warning-level issues."""
        return [
            issue
            for issue in self.issues
            if issue.severity is ValidationSeverity.WARNING
        ]

    @property
    def is_valid(self) -> bool:
        """Return whether validation found no errors."""
        return not self.errors


@dataclass(frozen=True)
class BuildRequest:
    """Build request container."""

    project_root: Path
    output_formats: tuple[BuildFormat, ...]


@dataclass(frozen=True)
class BuildResult:
    """Structured build result."""

    success: bool
    project_root: Path
    validation_result: ValidationResult
    requested_formats: tuple[BuildFormat, ...]
    completed_formats: tuple[BuildFormat, ...] = ()
    output_files: tuple[Path, ...] = ()
    message: str = ""
    warnings: tuple[str, ...] = ()
    stdout: str = ""
    stderr: str = ""


@dataclass
class ManuscriptDiscovery:
    """Raw manuscript discovery output."""

    project_root: Path
    manuscript_root: Path
    chapters: list[ChapterInfo] = field(default_factory=list)
    extra_markdown_files: list[Path] = field(default_factory=list)


__all__ = [
    "BuildFormat",
    "BuildRequest",
    "BuildResult",
    "ChapterInfo",
    "ManuscriptDiscovery",
    "ValidationIssue",
    "ValidationResult",
    "ValidationSeverity",
]
