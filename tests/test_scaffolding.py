"""Tests for project scaffolding."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from inkspire.errors import ProjectExistsError
from inkspire.project_config import load_project_config
from inkspire.recent_projects import get_recent_projects, normalize_project_path
from inkspire.scaffolding import create_project

if TYPE_CHECKING:
    from pathlib import Path


def test_create_project_scaffold_in_new_directory(tmp_path: Path) -> None:
    """Creating a project should write the expected scaffold."""
    project_root = create_project(
        tmp_path / "my-book",
        title="My Book",
        author="Author Name",
    )

    assert project_root == (tmp_path / "my-book").resolve()
    assert (project_root / "inkspire.toml").exists()
    assert (project_root / "metadata.yml").exists()
    assert (project_root / "epub.css").exists()
    assert (project_root / "manuscript").is_dir()
    assert (project_root / "manuscript" / "01-prologue.md").exists()
    assert (project_root / "manuscript" / "02-chapter-one.md").exists()
    assert (project_root / "dist").is_dir()

    config = load_project_config(project_root)
    assert config.cover_image == ""
    assert config.title == "My Book"


def test_create_project_scaffold_in_existing_empty_directory(
    tmp_path: Path,
) -> None:
    """An existing empty directory should be a valid scaffold target."""
    project_root = tmp_path / "existing"
    project_root.mkdir()

    created = create_project(project_root, title="Book", author="Author")

    assert created == project_root.resolve()
    assert (project_root / "inkspire.toml").exists()


def test_create_project_fails_for_non_empty_directory(tmp_path: Path) -> None:
    """A non-empty scaffold target should fail safely."""
    project_root = tmp_path / "existing"
    project_root.mkdir()
    (project_root / "notes.txt").write_text("occupied", encoding="utf-8")

    with pytest.raises(ProjectExistsError):
        create_project(project_root, title="Book", author="Author")


def test_create_project_registers_recent_project(tmp_path: Path) -> None:
    """Successful scaffold creation should register the project as recent."""
    project_root = create_project(
        tmp_path / "my-book",
        title="My Book",
        author="Author Name",
    )

    assert get_recent_projects() == [normalize_project_path(project_root)]
