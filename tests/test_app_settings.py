"""Tests for application settings."""

from __future__ import annotations

from typing import TYPE_CHECKING

from inkspire.app_settings import get_app_settings, save_app_settings

if TYPE_CHECKING:
    from pathlib import Path


def test_app_settings_default_recent_projects_empty() -> None:
    """App settings should default to an empty recent-project list."""
    settings = get_app_settings()
    assert settings.recent_projects == []


def test_app_settings_persist_recent_projects(tmp_path: Path) -> None:
    """App settings should persist recent projects across reloads."""
    settings = get_app_settings()
    settings.recent_projects = [str((tmp_path / "book").resolve())]
    save_app_settings(settings)

    reloaded = get_app_settings()
    assert reloaded.recent_projects == [str((tmp_path / "book").resolve())]
