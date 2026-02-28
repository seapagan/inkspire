"""Tests for the Inkspire CLI."""

from __future__ import annotations

import runpy
from typing import TYPE_CHECKING

import pytest
from typer.testing import CliRunner

from inkspire.cli import app
from inkspire.errors import (
    BuildError,
    BuildValidationError,
    InkspireError,
    PandocNotFoundError,
)
from inkspire.main import main
from inkspire.models import (
    BuildFormat,
    BuildResult,
    ValidationIssue,
    ValidationResult,
    ValidationSeverity,
)

if TYPE_CHECKING:
    from pathlib import Path

    from pytest_mock import MockerFixture

runner = CliRunner()


def test_cli_init_creates_project(tmp_path: Path) -> None:
    """The init command should scaffold a new project."""
    project_root = tmp_path / "my-book"

    result = runner.invoke(
        app,
        [
            "init",
            str(project_root),
            "--title",
            "My Book",
            "--author",
            "Author Name",
        ],
    )

    assert result.exit_code == 0
    assert "Created Inkspire project at" in result.stdout
    assert (project_root / "inkspire.toml").exists()


def test_cli_init_fails_for_non_empty_target(tmp_path: Path) -> None:
    """The init command should fail cleanly for non-empty directories."""
    project_root = tmp_path / "my-book"
    project_root.mkdir()
    (project_root / "notes.txt").write_text("occupied", encoding="utf-8")

    result = runner.invoke(
        app,
        [
            "init",
            str(project_root),
            "--title",
            "My Book",
            "--author",
            "Author Name",
        ],
    )

    assert result.exit_code == 1
    assert "already exists and is not empty" in result.stderr


def test_cli_help_works() -> None:
    """CLI help should be available through Typer."""
    result = runner.invoke(app, ["--help"])

    assert result.exit_code == 0
    assert "Inkspire command-line interface" in result.stdout


def test_cli_validate_reports_success(tmp_path: Path) -> None:
    """The validate command should succeed for a scaffolded project."""
    project_root = tmp_path / "my-book"
    init_result = runner.invoke(
        app,
        [
            "init",
            str(project_root),
            "--title",
            "My Book",
            "--author",
            "Author Name",
        ],
    )
    assert init_result.exit_code == 0

    result = runner.invoke(app, ["validate", str(project_root)])

    assert result.exit_code == 0
    assert "Validation passed (2 chapters, 0 warnings)." in result.stdout


def test_cli_validate_reports_failures(tmp_path: Path) -> None:
    """The validate command should return a non-zero exit code on errors."""
    project_root = tmp_path / "my-book"
    project_root.mkdir()

    result = runner.invoke(app, ["validate", str(project_root)])

    assert result.exit_code == 1
    assert "ERROR:" in result.stderr
    assert "config file" in result.stderr.lower()


def test_cli_validate_reports_line_numbers(tmp_path: Path) -> None:
    """Validation output should include line numbers for heading errors."""
    project_root = tmp_path / "my-book"
    init_result = runner.invoke(
        app,
        [
            "init",
            str(project_root),
            "--title",
            "My Book",
            "--author",
            "Author Name",
        ],
    )
    assert init_result.exit_code == 0
    chapter_path = project_root / "manuscript" / "01-prologue.md"
    chapter_path.write_text(
        "Not a heading\n\n# Later Heading\n",
        encoding="utf-8",
    )

    result = runner.invoke(app, ["validate", str(project_root)])

    assert result.exit_code == 1
    assert "manuscript/01-prologue.md]:1" in result.stderr


def test_cli_build_defaults_to_epub(
    tmp_path: Path,
    mocker: MockerFixture,
) -> None:
    """The build command should request EPUB when no flags are provided."""
    project_root = tmp_path / "book"
    build_project = mocker.patch(
        "inkspire.cli.build_project",
        return_value=BuildResult(
            success=True,
            project_root=project_root,
            validation_result=ValidationResult(
                project_root=project_root,
                manuscript_root=project_root / "manuscript",
            ),
            requested_formats=(BuildFormat.EPUB,),
            completed_formats=(BuildFormat.EPUB,),
            output_files=(project_root / "dist" / "my-book.epub",),
        ),
    )

    result = runner.invoke(app, ["build", str(project_root)])

    assert result.exit_code == 0
    assert "Built" in result.stdout
    request = build_project.call_args.args[0]
    assert request.output_formats == (BuildFormat.EPUB,)


def test_cli_build_explicit_epub_requests_epub_only(
    tmp_path: Path,
    mocker: MockerFixture,
) -> None:
    """The explicit --epub flag should request EPUB output."""
    project_root = tmp_path / "book"
    build_project = mocker.patch(
        "inkspire.cli.build_project",
        return_value=BuildResult(
            success=True,
            project_root=project_root,
            validation_result=ValidationResult(
                project_root=project_root,
                manuscript_root=project_root / "manuscript",
            ),
            requested_formats=(BuildFormat.EPUB,),
            completed_formats=(BuildFormat.EPUB,),
            output_files=(project_root / "dist" / "my-book.epub",),
        ),
    )

    result = runner.invoke(app, ["build", str(project_root), "--epub"])

    assert result.exit_code == 0
    request = build_project.call_args.args[0]
    assert request.output_formats == (BuildFormat.EPUB,)


def test_cli_build_reports_warnings(
    tmp_path: Path,
    mocker: MockerFixture,
) -> None:
    """Successful builds should surface non-fatal warnings."""
    project_root = tmp_path / "book"
    mocker.patch(
        "inkspire.cli.build_project",
        return_value=BuildResult(
            success=True,
            project_root=project_root,
            validation_result=ValidationResult(
                project_root=project_root,
                manuscript_root=project_root / "manuscript",
            ),
            requested_formats=(BuildFormat.EPUB,),
            completed_formats=(BuildFormat.EPUB,),
            output_files=(project_root / "dist" / "my-book.epub",),
            warnings=("epubcheck reported problems: warning text",),
        ),
    )

    result = runner.invoke(app, ["build", str(project_root)])

    assert result.exit_code == 0
    assert "WARNING: epubcheck reported problems: warning text" in result.stdout


def test_cli_build_reports_pandoc_failures(
    tmp_path: Path,
    mocker: MockerFixture,
) -> None:
    """Build failures should include the captured subprocess output."""
    project_root = tmp_path / "book"
    validation_result = ValidationResult(
        project_root=project_root,
        manuscript_root=project_root / "manuscript",
    )
    mocker.patch(
        "inkspire.cli.build_project",
        side_effect=BuildError(
            "Failed to build EPUB.",
            stderr="latex missing",
            validation_result=validation_result,
        ),
    )

    result = runner.invoke(app, ["build", str(project_root), "--pdf"])

    assert result.exit_code == 1
    assert "Error: Failed to build EPUB." in result.stderr
    assert "latex missing" in result.stderr


def test_cli_build_reports_stdout_and_stderr_on_failure(
    tmp_path: Path,
    mocker: MockerFixture,
) -> None:
    """Build failures should print stdout and stderr sections when present."""
    project_root = tmp_path / "book"
    validation_result = ValidationResult(
        project_root=project_root,
        manuscript_root=project_root / "manuscript",
    )
    mocker.patch(
        "inkspire.cli.build_project",
        side_effect=BuildError(
            "Failed to build EPUB.",
            stdout="pandoc stdout",
            stderr="pandoc stderr",
            validation_result=validation_result,
        ),
    )

    result = runner.invoke(app, ["build", str(project_root)])

    assert result.exit_code == 1
    assert "STDOUT:" in result.stderr
    assert "pandoc stdout" in result.stderr
    assert "STDERR:" in result.stderr
    assert "pandoc stderr" in result.stderr


def test_cli_build_all_requests_both_formats(
    tmp_path: Path,
    mocker: MockerFixture,
) -> None:
    """The --all flag should request both EPUB and PDF."""
    project_root = tmp_path / "book"
    build_project = mocker.patch(
        "inkspire.cli.build_project",
        return_value=BuildResult(
            success=True,
            project_root=project_root,
            validation_result=ValidationResult(
                project_root=project_root,
                manuscript_root=project_root / "manuscript",
            ),
            requested_formats=(BuildFormat.EPUB, BuildFormat.PDF),
            completed_formats=(BuildFormat.EPUB, BuildFormat.PDF),
            output_files=(
                project_root / "dist" / "my-book.epub",
                project_root / "dist" / "my-book.pdf",
            ),
        ),
    )

    result = runner.invoke(app, ["build", str(project_root), "--all"])

    assert result.exit_code == 0
    request = build_project.call_args.args[0]
    assert request.output_formats == (BuildFormat.EPUB, BuildFormat.PDF)


def test_cli_build_reports_validation_failures(
    tmp_path: Path,
    mocker: MockerFixture,
) -> None:
    """Validation-blocked builds should surface validation issues first."""
    project_root = tmp_path / "book"
    validation_result = ValidationResult(
        project_root=project_root,
        manuscript_root=project_root / "manuscript",
        issues=[
            ValidationIssue(
                severity=ValidationSeverity.ERROR,
                code="missing-config",
                message="Config file is missing.",
                path=project_root / "inkspire.toml",
            )
        ],
    )
    mocker.patch(
        "inkspire.cli.build_project",
        side_effect=BuildValidationError(
            "Build blocked by validation errors.",
            validation_result=validation_result,
        ),
    )

    result = runner.invoke(app, ["build", str(project_root)])

    assert result.exit_code == 1
    assert "ERROR: Config file is missing." in result.stderr
    assert "Build blocked by validation errors." in result.stderr


def test_cli_build_reports_missing_pandoc(
    tmp_path: Path,
    mocker: MockerFixture,
) -> None:
    """Missing Pandoc should be reported cleanly to CLI users."""
    project_root = tmp_path / "book"
    validation_result = ValidationResult(
        project_root=project_root,
        manuscript_root=project_root / "manuscript",
    )
    mocker.patch(
        "inkspire.cli.build_project",
        side_effect=PandocNotFoundError(
            "pandoc not found on PATH. Install pandoc and try again.",
            validation_result=validation_result,
        ),
    )

    result = runner.invoke(app, ["build", str(project_root)])

    assert result.exit_code == 1
    assert "pandoc not found on PATH" in result.stderr


def test_main_without_args_uses_tui_placeholder(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Bare invocation should reach the TUI placeholder path."""
    main([])

    captured = capsys.readouterr()
    assert "TUI is not implemented yet" in captured.out


def test_main_reports_inkspire_errors(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """CLI dispatch should convert Inkspire errors into user-facing failures."""

    def raise_inkspire_error(*, prog_name: str, args: list[str]) -> None:
        del prog_name, args
        message = "broken"
        raise InkspireError(message)

    monkeypatch.setattr("inkspire.main.app", raise_inkspire_error)

    with pytest.raises(SystemExit, match="1"):
        main(["init"])

    captured = capsys.readouterr()
    assert "Error: broken" in captured.err


def test_python_module_entrypoint_calls_main(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Python -m inkspire should delegate to inkspire.main.main."""
    called = {"value": False}

    def fake_main() -> None:
        called["value"] = True

    monkeypatch.setattr("inkspire.main.main", fake_main)

    runpy.run_module("inkspire", run_name="__main__")

    assert called["value"] is True
