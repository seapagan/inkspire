"""Application entrypoints for Inkspire."""

from __future__ import annotations

import sys
from typing import TYPE_CHECKING

import typer

from .cli import app
from .errors import InkspireError
from .tui.app import run_tui

if TYPE_CHECKING:
    from collections.abc import Sequence


def launch_tui() -> None:
    """Placeholder for the future Textual application launcher."""
    run_tui()


def main(argv: Sequence[str] | None = None) -> None:
    """Run the Inkspire CLI or dispatch to the future TUI."""
    args = list(sys.argv[1:] if argv is None else argv)

    if not args:
        launch_tui()
        return

    try:
        app(prog_name="inkspire", args=args)
    except InkspireError as exc:
        typer.echo(f"Error: {exc}", err=True)
        raise SystemExit(1) from exc
