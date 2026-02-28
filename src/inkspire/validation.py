"""Project and manuscript validation helpers."""

from __future__ import annotations

import re
from collections import defaultdict
from typing import TYPE_CHECKING

from .discovery import discover_flat_manuscript
from .errors import ProjectConfigError, ValidationError
from .models import (
    ChapterInfo,
    ValidationIssue,
    ValidationResult,
    ValidationSeverity,
)
from .project_config import PROJECT_CONFIG_NAME, load_project_config

if TYPE_CHECKING:
    from pathlib import Path

METADATA_FILE_NAME = "metadata.yml"
H1_PATTERN = re.compile(r"^#\s+\S")


def _add_issue(result: ValidationResult, issue: ValidationIssue) -> None:
    result.issues.append(issue)


def _read_lines(path: Path) -> list[str]:
    return path.read_text(encoding="utf-8").splitlines()


def _find_first_non_empty_line(lines: list[str]) -> tuple[int, str] | None:
    for index, line in enumerate(lines, start=1):
        if line.strip():
            return index, line
    return None


def _count_h1_headings(lines: list[str]) -> int:
    return sum(1 for line in lines if H1_PATTERN.match(line))


def _validate_required_build_inputs(
    result: ValidationResult,
    project_root: Path,
    css_path: str,
) -> None:
    metadata_path = project_root / METADATA_FILE_NAME
    if not metadata_path.exists():
        _add_issue(
            result,
            ValidationIssue(
                severity=ValidationSeverity.ERROR,
                code="missing-metadata",
                message=(
                    f"Required build input {METADATA_FILE_NAME} is missing."
                ),
                path=metadata_path,
            ),
        )

    stylesheet_path = project_root / css_path
    if not stylesheet_path.exists():
        _add_issue(
            result,
            ValidationIssue(
                severity=ValidationSeverity.ERROR,
                code="missing-css",
                message=f"Required stylesheet {css_path} is missing.",
                path=stylesheet_path,
            ),
        )


def _validate_chapter_structure(
    result: ValidationResult,
    chapter: ChapterInfo,
) -> None:
    lines = _read_lines(chapter.path)
    first_non_empty = _find_first_non_empty_line(lines)

    if first_non_empty is None:
        _add_issue(
            result,
            ValidationIssue(
                severity=ValidationSeverity.ERROR,
                code="empty-chapter",
                message="Chapter file must not be empty.",
                path=chapter.relative_path,
                chapter_number=chapter.number,
            ),
        )
        return

    line_number, line = first_non_empty
    if not H1_PATTERN.match(line):
        _add_issue(
            result,
            ValidationIssue(
                severity=ValidationSeverity.ERROR,
                code="missing-leading-h1",
                message="The first non-empty line must be a level-1 heading.",
                path=chapter.relative_path,
                line_number=line_number,
                chapter_number=chapter.number,
            ),
        )

    h1_count = _count_h1_headings(lines)
    if h1_count != 1:
        _add_issue(
            result,
            ValidationIssue(
                severity=ValidationSeverity.ERROR,
                code="invalid-h1-count",
                message=(
                    "Each chapter file must contain exactly one level-1 "
                    "heading."
                ),
                path=chapter.relative_path,
                chapter_number=chapter.number,
            ),
        )

    if H1_PATTERN.match(line):
        chapter.title = line[2:].strip()


def _validate_chapter_numbers(
    result: ValidationResult,
    chapters: list[ChapterInfo],
) -> None:
    by_number: dict[int, list[ChapterInfo]] = defaultdict(list)
    for chapter in chapters:
        by_number[chapter.number].append(chapter)

    for number in sorted(by_number):
        matching = by_number[number]
        if len(matching) > 1:
            filenames = ", ".join(
                chapter.relative_path.name for chapter in matching
            )
            _add_issue(
                result,
                ValidationIssue(
                    severity=ValidationSeverity.ERROR,
                    code="duplicate-chapter-number",
                    message=(
                        f"Chapter number {number:02d} is duplicated: "
                        f"{filenames}."
                    ),
                    chapter_number=number,
                ),
            )

    seen_numbers = set(by_number)
    for expected_number in range(1, max(seen_numbers) + 1):
        if expected_number not in seen_numbers:
            _add_issue(
                result,
                ValidationIssue(
                    severity=ValidationSeverity.ERROR,
                    code="missing-chapter-number",
                    message=f"Missing chapter number {expected_number:02d}.",
                    chapter_number=expected_number,
                ),
            )


def validate_project(project_root: Path) -> ValidationResult:
    """Validate an Inkspire project and return structured issues."""
    normalized_root = project_root.expanduser().resolve()
    result = ValidationResult(
        project_root=normalized_root,
        manuscript_root=normalized_root / "manuscript",
    )

    try:
        config = load_project_config(normalized_root)
    except ProjectConfigError as exc:
        _add_issue(
            result,
            ValidationIssue(
                severity=ValidationSeverity.ERROR,
                code="project-config-error",
                message=str(exc),
                path=normalized_root / PROJECT_CONFIG_NAME,
            ),
        )
        return result
    except Exception as exc:  # pragma: no cover - defensive wrapper
        message = "Unexpected validation failure"
        raise ValidationError(message) from exc

    result.manuscript_root = normalized_root / config.manuscript_dir
    _validate_required_build_inputs(result, normalized_root, config.css)

    discovery = discover_flat_manuscript(normalized_root, config.manuscript_dir)
    result.chapters = discovery.chapters

    if (
        not discovery.manuscript_root.exists()
        or not discovery.manuscript_root.is_dir()
    ):
        _add_issue(
            result,
            ValidationIssue(
                severity=ValidationSeverity.ERROR,
                code="missing-manuscript-directory",
                message="Configured manuscript directory does not exist.",
                path=discovery.manuscript_root,
            ),
        )
        return result

    for extra_markdown in discovery.extra_markdown_files:
        _add_issue(
            result,
            ValidationIssue(
                severity=ValidationSeverity.WARNING,
                code="non-numbered-markdown",
                message=(
                    "Non-numbered Markdown file found in manuscript directory."
                ),
                path=extra_markdown,
            ),
        )

    if not discovery.chapters:
        _add_issue(
            result,
            ValidationIssue(
                severity=ValidationSeverity.ERROR,
                code="no-numbered-chapters",
                message="At least one numbered manuscript file must exist.",
                path=discovery.manuscript_root,
            ),
        )
        return result

    _validate_chapter_numbers(result, discovery.chapters)

    for chapter in discovery.chapters:
        _validate_chapter_structure(result, chapter)

    return result


__all__ = [
    "METADATA_FILE_NAME",
    "validate_project",
]
