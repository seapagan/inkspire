"""Tests for the Inkspire CLI."""

from __future__ import annotations

import runpy
from typing import TYPE_CHECKING

import pytest
from typer.testing import CliRunner

from inkspire.cli import app
from inkspire.errors import InkspireError
from inkspire.main import main

if TYPE_CHECKING:
    from pathlib import Path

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
