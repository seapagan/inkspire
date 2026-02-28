"""Typer CLI application for Inkspire."""

from __future__ import annotations

from pathlib import Path
from typing import Annotated

import typer

from .builder import build_project
from .errors import InkspireError
from .models import (
    BuildFormat,
    BuildRequest,
    BuildResult,
    ValidationIssue,
    ValidationResult,
    ValidationSeverity,
)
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


def _resolve_build_formats(
    *,
    epub: bool,
    pdf: bool,
    all_formats: bool,
) -> tuple[BuildFormat, ...]:
    formats: list[BuildFormat] = []
    if all_formats:
        formats.extend([BuildFormat.EPUB, BuildFormat.PDF])
    else:
        if epub:
            formats.append(BuildFormat.EPUB)
        if pdf:
            formats.append(BuildFormat.PDF)

    if not formats:
        return (BuildFormat.EPUB,)

    return tuple(dict.fromkeys(formats))


def _echo_build_result(result: BuildResult) -> None:
    _echo_validation_result(result.validation_result)
    for output_file in result.output_files:
        typer.echo(f"Built {output_file}")
    for warning in result.warnings:
        typer.echo(f"WARNING: {warning}")


def _echo_build_error(exc: InkspireError) -> None:
    typer.echo(f"Error: {exc}", err=True)

    stdout = getattr(exc, "stdout", "")
    stderr = getattr(exc, "stderr", "")
    if stdout:
        typer.echo("STDOUT:", err=True)
        typer.echo(stdout, err=True)
    if stderr:
        typer.echo("STDERR:", err=True)
        typer.echo(stderr, err=True)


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


@app.command()
def build(
    path: Annotated[
        Path,
        typer.Argument(help="Project directory to build."),
    ] = DEFAULT_PROJECT_PATH,
    *,
    epub: bool = typer.Option(False, help="Build EPUB output."),
    pdf: bool = typer.Option(False, help="Build PDF output."),
    all_formats: bool = typer.Option(
        False,
        "--all",
        help="Build all supported output formats.",
    ),
) -> None:
    """Build output files for an Inkspire project."""
    request = BuildRequest(
        project_root=path,
        output_formats=_resolve_build_formats(
            epub=epub,
            pdf=pdf,
            all_formats=all_formats,
        ),
    )

    try:
        result = build_project(request)
    except InkspireError as exc:
        validation_result = getattr(exc, "validation_result", None)
        if isinstance(validation_result, ValidationResult):
            _echo_validation_result(validation_result)
        _echo_build_error(exc)
        raise typer.Exit(code=1) from exc

    _echo_build_result(result)


__all__ = ["app"]
