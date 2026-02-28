"""Pandoc and epubcheck integration helpers."""

from __future__ import annotations

import shutil
import subprocess
from typing import TYPE_CHECKING

from .errors import (
    EpubcheckExecutionError,
    PandocExecutionError,
    PandocNotFoundError,
)

if TYPE_CHECKING:
    from pathlib import Path

PANDOC_EXECUTABLE = "pandoc"
EPUBCHECK_EXECUTABLE = "epubcheck"


def find_pandoc() -> str | None:
    """Return the Pandoc executable path if available."""
    return shutil.which(PANDOC_EXECUTABLE)


def ensure_pandoc_available() -> None:
    """Raise if Pandoc is not available on PATH."""
    if find_pandoc() is None:
        message = "pandoc not found on PATH. Install pandoc and try again."
        raise PandocNotFoundError(message)


def run_pandoc(
    args: list[str],
    *,
    cwd: Path,
) -> subprocess.CompletedProcess[str]:
    """Run Pandoc with the given arguments."""
    pandoc_path = find_pandoc()
    if pandoc_path is None:
        message = "pandoc not found on PATH. Install pandoc and try again."
        raise PandocNotFoundError(message)

    command = [pandoc_path, *args]
    # This is the explicit, vetted process boundary for the local Pandoc tool.
    completed = subprocess.run(  # noqa: S603
        command,
        capture_output=True,
        check=False,
        cwd=cwd,
        text=True,
    )
    if completed.returncode != 0:
        message = f"pandoc failed with exit code {completed.returncode}."
        raise PandocExecutionError(
            message,
            command=tuple(command),
            returncode=completed.returncode,
            stdout=completed.stdout,
            stderr=completed.stderr,
        )
    return completed


def find_epubcheck() -> str | None:
    """Return the epubcheck executable path if available."""
    return shutil.which(EPUBCHECK_EXECUTABLE)


def run_epubcheck(
    epub_path: Path,
    *,
    cwd: Path,
) -> subprocess.CompletedProcess[str] | None:
    """Run epubcheck against a generated EPUB."""
    epubcheck_path = find_epubcheck()
    if epubcheck_path is None:
        return None

    command = [epubcheck_path, str(epub_path)]
    # This is the explicit, vetted process boundary
    # for the local epubcheck tool.
    completed = subprocess.run(  # noqa: S603
        command,
        capture_output=True,
        check=False,
        cwd=cwd,
        text=True,
    )
    if completed.returncode != 0:
        message = f"epubcheck failed with exit code {completed.returncode}."
        raise EpubcheckExecutionError(
            message,
            command=tuple(command),
            returncode=completed.returncode,
            stdout=completed.stdout,
            stderr=completed.stderr,
        )
    return completed


__all__ = [
    "EPUBCHECK_EXECUTABLE",
    "PANDOC_EXECUTABLE",
    "ensure_pandoc_available",
    "find_epubcheck",
    "find_pandoc",
    "run_epubcheck",
    "run_pandoc",
]
