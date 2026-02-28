"""Tests for Pandoc helper functions."""

from __future__ import annotations

import shutil
import subprocess
from typing import TYPE_CHECKING

import pytest

from inkspire import pandoc as pandoc_module
from inkspire.errors import (
    EpubcheckExecutionError,
    PandocExecutionError,
    PandocNotFoundError,
)

if TYPE_CHECKING:
    from pathlib import Path

    from pytest_mock import MockerFixture


def test_ensure_pandoc_available_raises_when_missing(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Missing Pandoc should raise a stable error."""
    monkeypatch.setattr(shutil, "which", lambda executable: None)

    with pytest.raises(PandocNotFoundError, match="pandoc not found"):
        pandoc_module.ensure_pandoc_available()


def test_run_pandoc_returns_completed_process(
    tmp_path: Path,
    mocker: MockerFixture,
) -> None:
    """Successful Pandoc calls should return the completed process."""
    completed = subprocess.CompletedProcess(
        args=["/usr/bin/pandoc", "input.md"],
        returncode=0,
        stdout="done",
        stderr="",
    )
    mocker.patch("inkspire.pandoc.find_pandoc", return_value="/usr/bin/pandoc")
    subprocess_run = mocker.patch(
        "inkspire.pandoc.subprocess.run",
        return_value=completed,
    )

    result = pandoc_module.run_pandoc(["input.md"], cwd=tmp_path)

    assert result is completed
    assert subprocess_run.call_args.args[0] == [
        "/usr/bin/pandoc",
        "input.md",
    ]


def test_run_pandoc_raises_when_pandoc_is_missing(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Calling run_pandoc should fail cleanly when Pandoc is unavailable."""
    monkeypatch.setattr(pandoc_module, "find_pandoc", lambda: None)

    with pytest.raises(PandocNotFoundError, match="pandoc not found"):
        pandoc_module.run_pandoc(["input.md"], cwd=tmp_path)


def test_run_pandoc_raises_with_captured_output(
    tmp_path: Path,
    mocker: MockerFixture,
) -> None:
    """Pandoc failures should carry stdout and stderr details."""
    mocker.patch("inkspire.pandoc.find_pandoc", return_value="/usr/bin/pandoc")
    mocker.patch(
        "inkspire.pandoc.subprocess.run",
        return_value=subprocess.CompletedProcess(
            args=["/usr/bin/pandoc", "input.md"],
            returncode=2,
            stdout="some stdout",
            stderr="some stderr",
        ),
    )

    with pytest.raises(PandocExecutionError, match="exit code 2") as exc_info:
        pandoc_module.run_pandoc(["input.md"], cwd=tmp_path)

    assert exc_info.value.stdout == "some stdout"
    assert exc_info.value.stderr == "some stderr"
    assert exc_info.value.command == ("/usr/bin/pandoc", "input.md")


def test_find_epubcheck_returns_none_when_missing(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Missing epubcheck should be treated as unavailable."""
    monkeypatch.setattr(shutil, "which", lambda executable: None)

    assert pandoc_module.find_epubcheck() is None


def test_run_epubcheck_is_a_noop_when_missing(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Missing epubcheck should not raise when the helper is called."""
    monkeypatch.setattr(shutil, "which", lambda executable: None)

    assert (
        pandoc_module.run_epubcheck(
            tmp_path / "book.epub",
            cwd=tmp_path,
        )
        is None
    )


def test_run_epubcheck_raises_with_captured_output(
    tmp_path: Path,
    mocker: MockerFixture,
) -> None:
    """Epubcheck failures should carry stderr details."""
    mocker.patch(
        "inkspire.pandoc.find_epubcheck",
        return_value="/usr/bin/epubcheck",
    )
    mocker.patch(
        "inkspire.pandoc.subprocess.run",
        return_value=subprocess.CompletedProcess(
            args=["/usr/bin/epubcheck", "book.epub"],
            returncode=1,
            stdout="stdout",
            stderr="stderr",
        ),
    )

    with pytest.raises(
        EpubcheckExecutionError,
        match="exit code 1",
    ) as exc_info:
        pandoc_module.run_epubcheck(tmp_path / "book.epub", cwd=tmp_path)

    assert exc_info.value.stdout == "stdout"
    assert exc_info.value.stderr == "stderr"


def test_run_epubcheck_returns_completed_process(
    tmp_path: Path,
    mocker: MockerFixture,
) -> None:
    """Successful epubcheck calls should return the completed process."""
    completed = subprocess.CompletedProcess(
        args=["/usr/bin/epubcheck", "book.epub"],
        returncode=0,
        stdout="ok",
        stderr="",
    )
    mocker.patch(
        "inkspire.pandoc.find_epubcheck",
        return_value="/usr/bin/epubcheck",
    )
    subprocess_run = mocker.patch(
        "inkspire.pandoc.subprocess.run",
        return_value=completed,
    )

    result = pandoc_module.run_epubcheck(tmp_path / "book.epub", cwd=tmp_path)

    assert result is completed
    assert subprocess_run.call_args.args[0] == [
        "/usr/bin/epubcheck",
        str(tmp_path / "book.epub"),
    ]
