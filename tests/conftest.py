"""Shared pytest fixtures for Inkspire."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from inkspire.app_settings import _reset_app_settings_cache

if TYPE_CHECKING:
    from collections.abc import Generator
    from pathlib import Path


@pytest.fixture(autouse=True)
def isolated_xdg_config(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> Generator[Path]:
    """Provide an isolated XDG config directory for each test."""
    config_home = tmp_path / ".config"
    monkeypatch.setenv("XDG_CONFIG_HOME", str(config_home))
    _reset_app_settings_cache()
    yield config_home
    _reset_app_settings_cache()
