"""Tests for the build pipeline."""

from __future__ import annotations

import subprocess
from typing import TYPE_CHECKING

import pytest

from inkspire.builder import (
    build_project,
    render_epub_pandoc_args,
    render_pdf_pandoc_args,
    resolve_output_dir,
    slugify_title,
)
from inkspire.errors import (
    BuildError,
    BuildValidationError,
    EpubcheckExecutionError,
    PandocExecutionError,
    PandocNotFoundError,
)
from inkspire.models import BuildFormat, BuildRequest
from inkspire.project_config import create_project_config
from inkspire.scaffolding import create_project
from inkspire.validation import validate_project

if TYPE_CHECKING:
    from collections.abc import Callable
    from pathlib import Path

    from pytest_mock import MockerFixture


@pytest.mark.parametrize(
    ("title", "expected"),
    [
        ("My Book", "my-book"),
        ("  My   Book!! ", "my-book"),
        ("___", "book"),
        ("Book 2: Redux", "book-2-redux"),
    ],
)
def test_slugify_title_normalizes_values(
    title: str,
    expected: str,
) -> None:
    """Book titles should become stable output slugs."""
    assert slugify_title(title) == expected


def test_render_epub_pandoc_args_includes_expected_flags(
    tmp_path: Path,
) -> None:
    """EPUB args should include metadata, CSS, TOC, and chapter level."""
    project_root = create_project(
        tmp_path / "book",
        title="Book",
        author="Author",
    )
    config = create_project_config(project_root, title="Book", author="Author")
    validation_result = validate_project(project_root)
    output_path = project_root / "dist" / "book.epub"

    args = render_epub_pandoc_args(
        config=config,
        chapters=validation_result.chapters,
        output_path=output_path,
    )

    assert args[:2] == [
        "manuscript/01-prologue.md",
        "manuscript/02-chapter-one.md",
    ]
    assert "--metadata-file=metadata.yml" in args
    assert "--css=epub.css" in args
    assert "--toc" in args
    assert "--epub-chapter-level=1" in args
    assert args[-2:] == ["-o", "dist/book.epub"]


def test_render_pdf_pandoc_args_omits_epub_only_flags(
    tmp_path: Path,
) -> None:
    """PDF args should omit EPUB-only CSS and chapter-level flags."""
    project_root = create_project(
        tmp_path / "book",
        title="Book",
        author="Author",
    )
    config = create_project_config(project_root, title="Book", author="Author")
    validation_result = validate_project(project_root)
    output_path = project_root / "dist" / "book.pdf"

    args = render_pdf_pandoc_args(
        config=config,
        chapters=validation_result.chapters,
        output_path=output_path,
    )

    assert args[:2] == [
        "manuscript/01-prologue.md",
        "manuscript/02-chapter-one.md",
    ]
    assert "--metadata-file=metadata.yml" in args
    assert "--toc" in args
    assert "--css=epub.css" not in args
    assert not any(arg.startswith("--epub-chapter-level") for arg in args)
    assert args[-2:] == ["-o", "dist/book.pdf"]


def test_render_epub_pandoc_args_requires_project_root(tmp_path: Path) -> None:
    """Build arg rendering should fail without a resolved project root."""
    config = create_project_config(tmp_path, title="Book", author="Author")
    config.project_root = None

    with pytest.raises(BuildError, match="missing project_root"):
        render_epub_pandoc_args(
            config=config,
            chapters=[],
            output_path=tmp_path / "dist" / "book.epub",
        )


@pytest.mark.parametrize(
    ("build_overrides", "render_fn", "output_name", "match"),
    [
        (
            {"output_dir": "dist", "toc": "yes", "chapter_level": 1},
            render_pdf_pandoc_args,
            "book.pdf",
            "build.toc must be a boolean",
        ),
        (
            {"output_dir": "dist", "toc": True, "chapter_level": "1"},
            render_epub_pandoc_args,
            "book.epub",
            "build.chapter_level must be an integer",
        ),
    ],
)
def test_render_pandoc_args_reject_invalid_build_config_values(
    tmp_path: Path,
    build_overrides: dict[str, object],
    render_fn: Callable[..., list[str]],
    output_name: str,
    match: str,
) -> None:
    """Arg rendering should reject invalid build config values."""
    config = create_project_config(tmp_path, title="Book", author="Author")
    config.build = build_overrides

    with pytest.raises(BuildError, match=match):
        render_fn(
            config=config,
            chapters=[],
            output_path=tmp_path / "dist" / output_name,
        )


def test_build_project_rejects_invalid_output_dir_type(
    tmp_path: Path,
    mocker: MockerFixture,
) -> None:
    """Build orchestration should reject non-string output_dir values."""
    project_root = create_project(
        tmp_path / "book",
        title="Book",
        author="Author",
    )
    config = create_project_config(project_root, title="Book", author="Author")
    config.build = {
        "output_dir": 123,
        "toc": True,
        "chapter_level": 1,
    }

    mocker.patch("inkspire.builder.ensure_pandoc_available")
    mocker.patch(
        "inkspire.builder.load_project_config",
        return_value=config,
    )

    with pytest.raises(
        BuildError,
        match=r"build\.output_dir must be a non-empty string",
    ):
        build_project(
            BuildRequest(
                project_root=project_root,
                output_formats=(BuildFormat.EPUB,),
            )
        )


def test_resolve_output_dir_uses_project_relative_path(tmp_path: Path) -> None:
    """Output directories should resolve relative to the project root."""
    project_root = tmp_path / "book"
    resolved = resolve_output_dir(project_root, "dist")

    assert resolved == (project_root / "dist").resolve()


def test_build_project_builds_epub_by_default(
    tmp_path: Path,
    mocker: MockerFixture,
) -> None:
    """An empty format request should default to EPUB."""
    project_root = create_project(
        tmp_path / "book",
        title="My Book",
        author="Author",
    )
    mocker.patch("inkspire.builder.ensure_pandoc_available")
    mocker.patch("inkspire.builder.find_epubcheck", return_value=None)
    run_pandoc = mocker.patch(
        "inkspire.builder.run_pandoc",
        return_value=subprocess.CompletedProcess(
            args=["pandoc"],
            returncode=0,
            stdout="ok",
            stderr="",
        ),
    )

    result = build_project(
        BuildRequest(project_root=project_root, output_formats=()),
    )

    assert result.success is True
    assert result.requested_formats == (BuildFormat.EPUB,)
    assert result.completed_formats == (BuildFormat.EPUB,)
    assert result.output_files == (project_root / "dist" / "my-book.epub",)
    assert run_pandoc.call_count == 1
    assert run_pandoc.call_args.args[0][:2] == [
        "manuscript/01-prologue.md",
        "manuscript/02-chapter-one.md",
    ]


def test_build_project_builds_all_requested_formats(
    tmp_path: Path,
    mocker: MockerFixture,
) -> None:
    """The builder should invoke Pandoc once per requested format."""
    project_root = create_project(
        tmp_path / "book",
        title="My Book",
        author="Author",
    )
    mocker.patch("inkspire.builder.ensure_pandoc_available")
    mocker.patch("inkspire.builder.find_epubcheck", return_value=None)
    run_pandoc = mocker.patch(
        "inkspire.builder.run_pandoc",
        side_effect=[
            subprocess.CompletedProcess(
                args=["pandoc"],
                returncode=0,
                stdout="epub ok",
                stderr="",
            ),
            subprocess.CompletedProcess(
                args=["pandoc"],
                returncode=0,
                stdout="pdf ok",
                stderr="",
            ),
        ],
    )

    result = build_project(
        BuildRequest(
            project_root=project_root,
            output_formats=(BuildFormat.EPUB, BuildFormat.PDF),
        )
    )

    assert result.completed_formats == (BuildFormat.EPUB, BuildFormat.PDF)
    assert result.output_files == (
        project_root / "dist" / "my-book.epub",
        project_root / "dist" / "my-book.pdf",
    )
    assert run_pandoc.call_count == 2


def test_build_project_stops_when_validation_fails(
    tmp_path: Path,
    mocker: MockerFixture,
) -> None:
    """Validation errors should block any Pandoc invocation."""
    project_root = tmp_path / "book"
    project_root.mkdir()
    run_pandoc = mocker.patch("inkspire.builder.run_pandoc")

    with pytest.raises(BuildValidationError, match="validation errors"):
        build_project(
            BuildRequest(
                project_root=project_root,
                output_formats=(BuildFormat.EPUB,),
            )
        )

    run_pandoc.assert_not_called()


def test_build_project_wraps_missing_pandoc_with_validation_result(
    tmp_path: Path,
    mocker: MockerFixture,
) -> None:
    """Missing Pandoc should preserve validation context on the raised error."""
    project_root = create_project(
        tmp_path / "book",
        title="My Book",
        author="Author",
    )
    mocker.patch(
        "inkspire.builder.ensure_pandoc_available",
        side_effect=PandocNotFoundError("pandoc not found on PATH."),
    )

    with pytest.raises(
        PandocNotFoundError,
        match="pandoc not found",
    ) as exc_info:
        build_project(
            BuildRequest(
                project_root=project_root,
                output_formats=(BuildFormat.EPUB,),
            )
        )

    assert exc_info.value.validation_result is not None
    assert (
        exc_info.value.validation_result.project_root == project_root.resolve()
    )


def test_build_project_surfaces_pandoc_failures_and_cleans_partial_output(
    tmp_path: Path,
    mocker: MockerFixture,
) -> None:
    """Pandoc failures should remove partial files and raise build errors."""
    project_root = create_project(
        tmp_path / "book",
        title="My Book",
        author="Author",
    )
    output_path = project_root / "dist" / "my-book.epub"

    mocker.patch("inkspire.builder.ensure_pandoc_available")
    mocker.patch("inkspire.builder.find_epubcheck", return_value=None)

    def raise_pandoc_error(args: list[str], *, cwd: Path) -> None:
        (cwd / args[-1]).write_text("partial", encoding="utf-8")
        message = "pandoc failed with exit code 2."
        raise PandocExecutionError(
            message,
            command=("pandoc", *args),
            returncode=2,
            stdout="stdout text",
            stderr="stderr text",
        )

    mocker.patch("inkspire.builder.run_pandoc", side_effect=raise_pandoc_error)

    with pytest.raises(BuildError, match="Failed to build EPUB") as exc_info:
        build_project(
            BuildRequest(
                project_root=project_root,
                output_formats=(BuildFormat.EPUB,),
            )
        )

    assert exc_info.value.stdout == "stdout text"
    assert exc_info.value.stderr == "stderr text"
    assert output_path.exists() is False


def test_build_project_records_epubcheck_failures_as_warnings(
    tmp_path: Path,
    mocker: MockerFixture,
) -> None:
    """Epubcheck failures should not fail an otherwise successful build."""
    project_root = create_project(
        tmp_path / "book",
        title="My Book",
        author="Author",
    )
    mocker.patch("inkspire.builder.ensure_pandoc_available")
    mocker.patch(
        "inkspire.builder.run_pandoc",
        return_value=subprocess.CompletedProcess(
            args=["pandoc"],
            returncode=0,
            stdout="ok",
            stderr="",
        ),
    )
    mocker.patch(
        "inkspire.builder.find_epubcheck",
        return_value="/usr/bin/epubcheck",
    )
    mocker.patch(
        "inkspire.builder.run_epubcheck",
        side_effect=EpubcheckExecutionError(
            "epubcheck failed with exit code 1.",
            stderr="invalid package",
        ),
    )

    result = build_project(
        BuildRequest(
            project_root=project_root,
            output_formats=(BuildFormat.EPUB,),
        )
    )

    assert result.success is True
    assert result.warnings == ("epubcheck reported problems: invalid package",)
