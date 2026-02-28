"""Manuscript discovery helpers for flat-file projects."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING

from .models import ChapterInfo, ManuscriptDiscovery

if TYPE_CHECKING:
    from pathlib import Path

CHAPTER_FILE_PATTERN = re.compile(r"^(?P<number>\d+)-(?P<slug>.+)\.md$")


def parse_chapter_filename(filename: str) -> tuple[int, str] | None:
    """Parse a numbered chapter filename."""
    match = CHAPTER_FILE_PATTERN.fullmatch(filename)
    if match is None:
        return None
    return int(match.group("number")), match.group("slug")


def get_manuscript_root(project_root: Path, manuscript_dir: str) -> Path:
    """Return the normalized manuscript root for the project."""
    return project_root.expanduser().resolve() / manuscript_dir


def discover_flat_manuscript(
    project_root: Path,
    manuscript_dir: str,
) -> ManuscriptDiscovery:
    """Discover numbered chapters and stray markdown in the manuscript root."""
    normalized_root = project_root.expanduser().resolve()
    manuscript_root = get_manuscript_root(normalized_root, manuscript_dir)
    discovery = ManuscriptDiscovery(
        project_root=normalized_root,
        manuscript_root=manuscript_root,
    )

    if not manuscript_root.exists() or not manuscript_root.is_dir():
        return discovery

    for entry in sorted(manuscript_root.iterdir(), key=lambda item: item.name):
        if not entry.is_file() or entry.suffix.lower() != ".md":
            continue

        parsed = parse_chapter_filename(entry.name)
        relative_path = entry.relative_to(normalized_root)
        if parsed is None:
            discovery.extra_markdown_files.append(relative_path)
            continue

        number, slug = parsed
        discovery.chapters.append(
            ChapterInfo(
                number=number,
                slug=slug,
                path=entry,
                relative_path=relative_path,
            )
        )

    discovery.chapters.sort(
        key=lambda chapter: (chapter.number, chapter.path.name)
    )
    discovery.extra_markdown_files.sort()
    return discovery


__all__ = [
    "CHAPTER_FILE_PATTERN",
    "discover_flat_manuscript",
    "get_manuscript_root",
    "parse_chapter_filename",
]
