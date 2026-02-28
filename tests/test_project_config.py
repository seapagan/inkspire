"""Tests for project configuration persistence."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from inkspire.errors import ProjectConfigError
from inkspire.project_config import (
    PROJECT_CONFIG_NAME,
    create_project_config,
    load_project_config,
    load_project_config_from_file,
    save_project_config,
)

if TYPE_CHECKING:
    from pathlib import Path


def test_project_config_serializes_without_section_header(
    tmp_path: Path,
) -> None:
    """Project config should be written as a flat top-level TOML manifest."""
    config = create_project_config(tmp_path, title="Book", author="Author")

    save_project_config(config)

    content = (tmp_path / PROJECT_CONFIG_NAME).read_text(encoding="utf-8")
    assert "[inkspire]" not in content
    assert 'title = "Book"' in content
    assert "[build]" in content


def test_project_config_loads_from_root_and_file(tmp_path: Path) -> None:
    """Project config should load from both project roots and explicit files."""
    config = create_project_config(tmp_path, title="Book", author="Author")
    save_project_config(config)

    from_root = load_project_config(tmp_path)
    from_file = load_project_config_from_file(tmp_path / PROJECT_CONFIG_NAME)

    assert from_root.title == "Book"
    assert from_file.author == "Author"
    assert from_root.project_root == tmp_path.resolve()
    assert from_file.config_path == (tmp_path / PROJECT_CONFIG_NAME).resolve()


def test_project_config_rejects_bad_filename(tmp_path: Path) -> None:
    """Loading project config from the wrong filename should fail."""
    with pytest.raises(ProjectConfigError):
        load_project_config_from_file(tmp_path / "wrong.toml")


def test_project_config_rejects_invalid_values(tmp_path: Path) -> None:
    """Basic structural validation should reject invalid config values."""
    with pytest.raises(ProjectConfigError):
        create_project_config(tmp_path, title="", author="Author")

    with pytest.raises(ProjectConfigError):
        create_project_config(tmp_path, title="Book", author="")

    with pytest.raises(ProjectConfigError):
        create_project_config(
            tmp_path,
            title="Book",
            author="Author",
            manuscript_dir="/absolute",
        )

    with pytest.raises(ProjectConfigError):
        create_project_config(
            tmp_path,
            title="Book",
            author="Author",
            build={"output_dir": "dist", "toc": True, "chapter_level": 7},
        )
