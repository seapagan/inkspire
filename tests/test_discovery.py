"""Tests for manuscript discovery."""

from __future__ import annotations

from pathlib import Path

from inkspire.discovery import discover_flat_manuscript, parse_chapter_filename
from inkspire.scaffolding import create_project


def test_parse_chapter_filename_accepts_numbered_markdown() -> None:
    """Numbered chapter filenames should parse into number and slug."""
    assert parse_chapter_filename("01-prologue.md") == (1, "prologue")
    assert parse_chapter_filename("notes.md") is None


def test_discover_flat_manuscript_finds_chapters_and_extra_markdown(
    tmp_path: Path,
) -> None:
    """Discovery should return sorted chapters and stray markdown warnings."""
    project_root = create_project(
        tmp_path / "book",
        title="Book",
        author="Author",
    )
    manuscript_root = project_root / "manuscript"
    (manuscript_root / "10-epilogue.md").write_text(
        "# Epilogue\n\nDone.\n",
        encoding="utf-8",
    )
    (manuscript_root / "03-middle.md").write_text(
        "# Middle\n\nStory.\n",
        encoding="utf-8",
    )
    (manuscript_root / "notes.md").write_text(
        "scratch notes\n",
        encoding="utf-8",
    )
    (manuscript_root / "assets").mkdir()
    (manuscript_root / "assets" / "ignored.md").write_text(
        "# Ignored\n",
        encoding="utf-8",
    )

    discovery = discover_flat_manuscript(project_root, "manuscript")

    assert [chapter.number for chapter in discovery.chapters] == [1, 2, 3, 10]
    assert discovery.extra_markdown_files == [Path("manuscript/notes.md")]
