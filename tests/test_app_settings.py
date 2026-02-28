"""Tests for application settings."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from inkspire import app_settings
from inkspire.app_settings import (
    get_app_settings,
    load_app_settings,
    save_app_settings,
)
from inkspire.errors import AppSettingsError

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


def test_load_app_settings_returns_singleton() -> None:
    """load_app_settings should delegate to the singleton loader."""
    assert load_app_settings() is get_app_settings()


def test_wrap_settings_error_translates_known_and_unknown_errors() -> None:
    """Known settings errors keep their message; unknown ones do not."""
    known = app_settings._wrap_settings_error(ValueError("broken"))
    unknown = app_settings._wrap_settings_error(RuntimeError("boom"))

    assert str(known) == "broken"
    assert str(unknown) == "Unexpected application settings error"


def test_save_app_settings_wraps_persistence_failures(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """save_app_settings should translate unexpected persistence failures."""
    settings = get_app_settings()

    def raise_runtime_error() -> None:
        message = "boom"
        raise RuntimeError(message)

    monkeypatch.setattr(settings, "save", raise_runtime_error)

    with pytest.raises(
        AppSettingsError,
        match="Unexpected application settings error",
    ):
        save_app_settings(settings)
