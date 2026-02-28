"""Tests for the Inkspire CLI."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest  # noqa: TC002
from typer.testing import CliRunner

from inkspire.cli import app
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


def test_main_without_args_uses_tui_placeholder(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Bare invocation should reach the TUI placeholder path."""
    main([])

    captured = capsys.readouterr()
    assert "TUI is not implemented yet" in captured.out
