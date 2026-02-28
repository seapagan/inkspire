"""Typer CLI application for Inkspire."""

from __future__ import annotations

from pathlib import Path
from typing import Annotated

import typer

from .errors import InkspireError
from .scaffolding import create_project

DEFAULT_PROJECT_PATH = Path()

app = typer.Typer(
    add_completion=False,
    help="Inkspire command-line interface.",
    no_args_is_help=False,
)


@app.callback()
def main_callback() -> None:
    """Inkspire command group."""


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


__all__ = ["app"]
