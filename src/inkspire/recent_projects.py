"""Helpers for storing and querying recently used projects."""

from __future__ import annotations

from pathlib import Path

from .app_settings import get_app_settings, save_app_settings
from .errors import RecentProjectsError

MAX_RECENT_PROJECTS = 10


def normalize_project_path(path: Path) -> Path:
    """Return a normalized absolute project path."""
    return path.expanduser().resolve()


def _load_recent_projects() -> list[Path]:
    settings = get_app_settings()
    return [
        normalize_project_path(Path(item))
        for item in settings.recent_projects
    ]


def _save_recent_projects(projects: list[Path]) -> list[Path]:
    settings = get_app_settings()
    settings.recent_projects = [str(path) for path in projects]
    save_app_settings(settings)
    return projects


def register_recent_project(
    path: Path,
    *,
    max_entries: int = MAX_RECENT_PROJECTS,
) -> list[Path]:
    """Add a project to the recent list."""
    try:
        normalized = normalize_project_path(path)
        projects = [
            item for item in _load_recent_projects() if item != normalized
        ]
        projects.insert(0, normalized)
        return _save_recent_projects(projects[:max_entries])
    except Exception as exc:  # pragma: no cover - defensive wrapper
        if isinstance(exc, RecentProjectsError):
            raise
        raise RecentProjectsError(str(exc)) from exc


def get_recent_projects(*, existing_only: bool = False) -> list[Path]:
    """Return recent project paths."""
    try:
        projects = _load_recent_projects()
        if existing_only:
            result = [path for path in projects if path.exists()]
        else:
            result = projects
    except Exception as exc:  # pragma: no cover - defensive wrapper
        if isinstance(exc, RecentProjectsError):
            raise
        raise RecentProjectsError(str(exc)) from exc
    else:
        return result


def remove_recent_project(path: Path) -> list[Path]:
    """Remove a project from the recent list."""
    try:
        normalized = normalize_project_path(path)
        projects = [
            item for item in _load_recent_projects() if item != normalized
        ]
        return _save_recent_projects(projects)
    except Exception as exc:  # pragma: no cover - defensive wrapper
        if isinstance(exc, RecentProjectsError):
            raise
        raise RecentProjectsError(str(exc)) from exc


def clear_recent_projects() -> None:
    """Clear all recent projects."""
    try:
        _save_recent_projects([])
    except Exception as exc:  # pragma: no cover - defensive wrapper
        if isinstance(exc, RecentProjectsError):
            raise
        raise RecentProjectsError(str(exc)) from exc


__all__ = [
    "MAX_RECENT_PROJECTS",
    "clear_recent_projects",
    "get_recent_projects",
    "normalize_project_path",
    "register_recent_project",
    "remove_recent_project",
]
