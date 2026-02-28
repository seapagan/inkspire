"""Tests for recent-project storage helpers."""

from __future__ import annotations

from typing import TYPE_CHECKING

from inkspire.recent_projects import (
    clear_recent_projects,
    get_recent_projects,
    normalize_project_path,
    register_recent_project,
    remove_recent_project,
)

if TYPE_CHECKING:
    from pathlib import Path


def test_register_recent_project_stores_absolute_path(tmp_path: Path) -> None:
    """Registered projects should be stored as resolved absolute paths."""
    project = tmp_path / "book"
    project.mkdir()

    results = register_recent_project(project)

    assert results == [normalize_project_path(project)]


def test_duplicate_recent_project_moves_to_front(tmp_path: Path) -> None:
    """Registering a project twice should move it to the front without dupes."""
    first = tmp_path / "first"
    second = tmp_path / "second"
    first.mkdir()
    second.mkdir()

    register_recent_project(first)
    register_recent_project(second)
    results = register_recent_project(first)

    assert results == [
        normalize_project_path(first),
        normalize_project_path(second),
    ]


def test_get_recent_projects_existing_only_filters_missing(
    tmp_path: Path,
) -> None:
    """Filtering to existing projects should drop missing paths."""
    existing = tmp_path / "existing"
    missing = tmp_path / "missing"
    existing.mkdir()

    register_recent_project(existing)
    register_recent_project(missing)

    assert get_recent_projects(existing_only=True) == [
        normalize_project_path(existing),
    ]


def test_remove_and_clear_recent_projects(tmp_path: Path) -> None:
    """Removing and clearing recent projects should update stored state."""
    first = tmp_path / "first"
    second = tmp_path / "second"
    first.mkdir()
    second.mkdir()

    register_recent_project(first)
    register_recent_project(second)

    remaining = remove_recent_project(first)
    assert remaining == [normalize_project_path(second)]

    clear_recent_projects()
    assert get_recent_projects() == []
