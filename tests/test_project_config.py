"""Tests for project configuration persistence."""

from __future__ import annotations

from typing import TYPE_CHECKING, cast

import pytest

from inkspire import project_config as project_config_module
from inkspire.errors import ProjectConfigError
from inkspire.project_config import (
    PROJECT_CONFIG_NAME,
    create_project_config,
    load_project_config,
    load_project_config_from_file,
    project_config_exists,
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


@pytest.mark.parametrize(
    ("overrides", "match"),
    [
        ({"cover_image": "/absolute/cover.jpg"}, "cover_image"),
        ({"build": "not-a-dict"}, "build must be a TOML table"),
        (
            {"build": {"output_dir": "", "toc": True, "chapter_level": 1}},
            "build.output_dir",
        ),
        (
            {
                "build": {
                    "output_dir": "/absolute/dist",
                    "toc": True,
                    "chapter_level": 1,
                }
            },
            "build.output_dir must be a relative path",
        ),
        (
            {"build": {"output_dir": "dist", "toc": "yes", "chapter_level": 1}},
            "build.toc",
        ),
        (
            {
                "build": {
                    "output_dir": "dist",
                    "toc": True,
                    "chapter_level": "1",
                }
            },
            "build.chapter_level must be an integer",
        ),
    ],
)
def test_project_config_rejects_additional_invalid_values(
    tmp_path: Path,
    overrides: dict[str, object],
    match: str,
) -> None:
    """Validation should reject the remaining invalid config branches."""
    config_overrides = cast("dict[str, str | dict[str, object]]", overrides)

    with pytest.raises(ProjectConfigError, match=match):
        create_project_config(
            tmp_path,
            title="Book",
            author="Author",
            **config_overrides,
        )


def test_project_config_rejects_unknown_fields(tmp_path: Path) -> None:
    """Unknown override fields should fail fast."""
    message = "Unknown project config field"
    with pytest.raises(ProjectConfigError, match=message):
        create_project_config(
            tmp_path,
            title="Book",
            author="Author",
            not_a_field="nope",
        )


def test_project_config_rejects_directory_path(tmp_path: Path) -> None:
    """Loading from a directory should fail before reading config."""
    with pytest.raises(ProjectConfigError, match="must be a file"):
        load_project_config_from_file(tmp_path)


def test_project_config_exists_reports_presence(tmp_path: Path) -> None:
    """project_config_exists should report both missing and existing files."""
    assert project_config_exists(tmp_path) is False

    config = create_project_config(tmp_path, title="Book", author="Author")
    save_project_config(config)

    assert project_config_exists(tmp_path) is True


def test_load_project_config_wraps_known_errors(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """Known underlying settings errors should be wrapped consistently."""

    def raise_value_error(*args: object, **kwargs: object) -> None:
        del args, kwargs
        message = "known failure"
        raise ValueError(message)

    monkeypatch.setattr(
        project_config_module,
        "_build_project_config",
        raise_value_error,
    )

    with pytest.raises(ProjectConfigError, match="known failure"):
        load_project_config(tmp_path)


def test_save_project_config_wraps_unknown_errors(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """Unexpected save failures should become stable project config errors."""
    config = create_project_config(tmp_path, title="Book", author="Author")

    def raise_runtime_error() -> None:
        message = "boom"
        raise RuntimeError(message)

    monkeypatch.setattr(config, "save", raise_runtime_error)

    with pytest.raises(
        ProjectConfigError,
        match="Unexpected project configuration error",
    ):
        save_project_config(config)
