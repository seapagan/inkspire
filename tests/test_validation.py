"""Tests for project and manuscript validation."""

from __future__ import annotations

from typing import TYPE_CHECKING

from inkspire.models import ValidationSeverity
from inkspire.scaffolding import create_project
from inkspire.validation import validate_project

if TYPE_CHECKING:
    from pathlib import Path


def test_validate_project_accepts_scaffolded_project(tmp_path: Path) -> None:
    """A freshly scaffolded project should validate cleanly."""
    project_root = create_project(
        tmp_path / "book",
        title="Book",
        author="Author",
    )

    result = validate_project(project_root)

    assert result.is_valid is True
    assert result.issues == []
    assert [chapter.number for chapter in result.chapters] == [1, 2]


def test_validate_project_warns_on_non_numbered_markdown(
    tmp_path: Path,
) -> None:
    """Stray markdown files should be warnings, not fatal errors."""
    project_root = create_project(
        tmp_path / "book",
        title="Book",
        author="Author",
    )
    (project_root / "manuscript" / "notes.md").write_text(
        "scratch notes\n",
        encoding="utf-8",
    )

    result = validate_project(project_root)

    assert result.is_valid is True
    assert len(result.warnings) == 1
    assert result.warnings[0].severity is ValidationSeverity.WARNING
    assert result.warnings[0].code == "non-numbered-markdown"


def test_validate_project_reports_missing_manuscript_directory(
    tmp_path: Path,
) -> None:
    """A missing manuscript directory should fail validation."""
    project_root = create_project(
        tmp_path / "book",
        title="Book",
        author="Author",
    )
    manuscript_root = project_root / "manuscript"
    for chapter_file in manuscript_root.iterdir():
        chapter_file.unlink()
    manuscript_root.rmdir()

    result = validate_project(project_root)

    assert result.is_valid is False
    assert result.errors[0].code == "missing-manuscript-directory"


def test_validate_project_reports_missing_required_build_inputs(
    tmp_path: Path,
) -> None:
    """Missing metadata and stylesheet files should fail validation."""
    project_root = create_project(
        tmp_path / "book",
        title="Book",
        author="Author",
    )
    (project_root / "metadata.yml").unlink()
    (project_root / "epub.css").unlink()

    result = validate_project(project_root)

    assert result.is_valid is False
    assert {issue.code for issue in result.errors} == {
        "missing-css",
        "missing-metadata",
    }


def test_validate_project_reports_no_numbered_chapters(tmp_path: Path) -> None:
    """At least one numbered chapter file is required."""
    project_root = create_project(
        tmp_path / "book",
        title="Book",
        author="Author",
    )
    manuscript_root = project_root / "manuscript"
    for chapter_file in manuscript_root.glob("*.md"):
        chapter_file.unlink()
    (manuscript_root / "notes.md").write_text("scratch\n", encoding="utf-8")

    result = validate_project(project_root)

    assert result.is_valid is False
    assert result.errors[0].code == "no-numbered-chapters"
    assert result.warnings[0].code == "non-numbered-markdown"


def test_validate_project_reports_duplicate_and_missing_numbers(
    tmp_path: Path,
) -> None:
    """Duplicate chapter numbers and gaps should both be reported."""
    project_root = create_project(
        tmp_path / "book",
        title="Book",
        author="Author",
    )
    manuscript_root = project_root / "manuscript"
    (manuscript_root / "02-chapter-one.md").unlink()
    (manuscript_root / "01-another.md").write_text(
        "# Another\n\nText.\n",
        encoding="utf-8",
    )
    (manuscript_root / "03-third.md").write_text(
        "# Third\n\nText.\n",
        encoding="utf-8",
    )

    result = validate_project(project_root)

    assert result.is_valid is False
    assert {issue.code for issue in result.errors} == {
        "duplicate-chapter-number",
        "missing-chapter-number",
    }


def test_validate_project_reports_empty_and_invalid_heading_files(
    tmp_path: Path,
) -> None:
    """Empty chapters and bad heading structure should fail validation."""
    project_root = create_project(
        tmp_path / "book",
        title="Book",
        author="Author",
    )
    manuscript_root = project_root / "manuscript"
    (manuscript_root / "01-prologue.md").write_text("", encoding="utf-8")
    (manuscript_root / "02-chapter-one.md").write_text(
        "Intro first\n\n# Chapter One\n\n# Extra Heading\n",
        encoding="utf-8",
    )

    result = validate_project(project_root)

    assert result.is_valid is False
    assert {issue.code for issue in result.errors} == {
        "empty-chapter",
        "invalid-h1-count",
        "missing-leading-h1",
    }


def test_validate_project_reports_config_errors(tmp_path: Path) -> None:
    """Config load failures should be returned as validation errors."""
    project_root = tmp_path / "book"
    project_root.mkdir()

    result = validate_project(project_root)

    assert result.is_valid is False
    assert result.errors[0].code == "project-config-error"


def test_validate_project_ignores_markdown_outside_manuscript_root(
    tmp_path: Path,
) -> None:
    """Markdown outside the manuscript directory should not affect discovery."""
    project_root = create_project(
        tmp_path / "book",
        title="Book",
        author="Author",
    )
    (project_root / "notes.md").write_text("# External\n", encoding="utf-8")

    result = validate_project(project_root)

    assert result.is_valid is True
    assert result.issues == []
