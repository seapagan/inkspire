"""Typer CLI application for Inkspire."""

from __future__ import annotations

from pathlib import Path
from typing import Annotated

import typer

from .errors import InkspireError
from .models import ValidationIssue, ValidationResult, ValidationSeverity
from .scaffolding import create_project
from .validation import validate_project

DEFAULT_PROJECT_PATH = Path()

app = typer.Typer(
    add_completion=False,
    help="Inkspire command-line interface.",
    no_args_is_help=False,
)


@app.callback()
def main_callback() -> None:
    """Inkspire command group."""


def _format_issue(issue: ValidationIssue) -> str:
    prefix = (
        "ERROR" if issue.severity is ValidationSeverity.ERROR else "WARNING"
    )
    location = ""
    if issue.path is not None:
        location = f" [{issue.path}]"
    if issue.line_number is not None:
        location = f"{location}:{issue.line_number}"
    return f"{prefix}: {issue.message}{location}"


def _echo_validation_result(result: ValidationResult) -> None:
    for issue in result.issues:
        stream_is_error = issue.severity is ValidationSeverity.ERROR
        typer.echo(_format_issue(issue), err=stream_is_error)


@app.command()
def init(
    path: Annotated[
        Path,
        typer.Argument(help="Directory for the new project."),
    ] = DEFAULT_PROJECT_PATH,
    *,
    title: str = typer.Option("My Book", help="Project title."),
    author: str = typer.Option("Author Name", help="Project author."),
    language: str = typer.Option("en-GB", help="Project language."),
) -> None:
    """Create a new Inkspire project scaffold."""
    try:
        created = create_project(
            path,
            title=title,
            author=author,
            language=language,
        )
    except InkspireError as exc:
        typer.echo(f"Error: {exc}", err=True)
        raise typer.Exit(code=1) from exc

    typer.echo(f"Created Inkspire project at {created}")


@app.command()
def validate(
    path: Annotated[
        Path,
        typer.Argument(help="Project directory to validate."),
    ] = DEFAULT_PROJECT_PATH,
) -> None:
    """Validate an Inkspire project."""
    result = validate_project(path)
    _echo_validation_result(result)

    if result.is_valid:
        chapter_count = len(result.chapters)
        warning_count = len(result.warnings)
        typer.echo(
            "Validation passed "
            f"({chapter_count} chapters, {warning_count} warnings)."
        )
        return

    raise typer.Exit(code=1)


__all__ = ["app"]
