"""Core build pipeline orchestration."""

from __future__ import annotations

import re
from contextlib import suppress
from typing import TYPE_CHECKING

from .errors import (
    BuildError,
    BuildValidationError,
    EpubcheckExecutionError,
    PandocExecutionError,
    PandocNotFoundError,
)
from .models import BuildFormat, BuildRequest, BuildResult, ChapterInfo
from .pandoc import (
    ensure_pandoc_available,
    find_epubcheck,
    run_epubcheck,
    run_pandoc,
)
from .project_config import InkspireProjectConfig, load_project_config
from .validation import METADATA_FILE_NAME, validate_project

if TYPE_CHECKING:
    from pathlib import Path

SLUG_REPLACEMENT_PATTERN = re.compile(r"[^a-z0-9]+")
DEFAULT_BOOK_SLUG = "book"


def slugify_title(title: str) -> str:
    """Return a filesystem-friendly slug for a book title."""
    normalized = title.strip().lower()
    normalized = SLUG_REPLACEMENT_PATTERN.sub("-", normalized)
    slug = normalized.strip("-")
    return slug or DEFAULT_BOOK_SLUG


def resolve_output_dir(project_root: Path, output_dir: str) -> Path:
    """Resolve a project-relative output directory."""
    normalized_root = project_root.expanduser().resolve()
    relative_output_dir = normalized_root / output_dir
    return relative_output_dir.resolve()


def _require_project_root(config: InkspireProjectConfig) -> Path:
    if config.project_root is None:
        message = "Project configuration is missing project_root."
        raise BuildError(message)
    return config.project_root


def _get_output_dir_name(config: InkspireProjectConfig) -> str:
    output_dir = config.build.get("output_dir")
    if not isinstance(output_dir, str):
        message = "build.output_dir must be a non-empty string."
        raise BuildError(message)
    return output_dir


def _get_toc_enabled(config: InkspireProjectConfig) -> bool:
    toc = config.build.get("toc")
    if not isinstance(toc, bool):
        message = "build.toc must be a boolean."
        raise BuildError(message)
    return toc


def _get_chapter_level(config: InkspireProjectConfig) -> int:
    chapter_level = config.build.get("chapter_level")
    if not isinstance(chapter_level, int):
        message = "build.chapter_level must be an integer."
        raise BuildError(message)
    return chapter_level


def _chapter_args(chapters: list[ChapterInfo]) -> list[str]:
    return [str(chapter.relative_path) for chapter in chapters]


def render_epub_pandoc_args(
    *,
    config: InkspireProjectConfig,
    chapters: list[ChapterInfo],
    output_path: Path,
) -> list[str]:
    """Render Pandoc arguments for an EPUB build."""
    project_root = _require_project_root(config)
    toc_enabled = _get_toc_enabled(config)
    chapter_level = _get_chapter_level(config)
    relative_output_path = output_path.relative_to(project_root)

    args = [
        *_chapter_args(chapters),
        f"--metadata-file={METADATA_FILE_NAME}",
        f"--css={config.css}",
    ]
    if toc_enabled:
        args.append("--toc")
    args.append(f"--epub-chapter-level={chapter_level}")
    args.extend(["-o", str(relative_output_path)])
    return args


def render_pdf_pandoc_args(
    *,
    config: InkspireProjectConfig,
    chapters: list[ChapterInfo],
    output_path: Path,
) -> list[str]:
    """Render Pandoc arguments for a PDF build."""
    project_root = _require_project_root(config)
    toc_enabled = _get_toc_enabled(config)
    relative_output_path = output_path.relative_to(project_root)

    args = [
        *_chapter_args(chapters),
        f"--metadata-file={METADATA_FILE_NAME}",
    ]
    if toc_enabled:
        args.append("--toc")
    args.extend(["-o", str(relative_output_path)])
    return args


def _build_output_path(
    *,
    output_dir: Path,
    slug: str,
    build_format: BuildFormat,
) -> Path:
    return output_dir / f"{slug}.{build_format.value}"


def _format_epubcheck_warning(exc: EpubcheckExecutionError) -> str:
    details = exc.stderr.strip() or exc.stdout.strip() or str(exc)
    return f"epubcheck reported problems: {details}"


def _build_single_format(
    *,
    build_format: BuildFormat,
    config: InkspireProjectConfig,
    chapters: list[ChapterInfo],
    output_path: Path,
) -> tuple[str, str]:
    project_root = _require_project_root(config)
    args = (
        render_epub_pandoc_args(
            config=config,
            chapters=chapters,
            output_path=output_path,
        )
        if build_format is BuildFormat.EPUB
        else render_pdf_pandoc_args(
            config=config,
            chapters=chapters,
            output_path=output_path,
        )
    )

    try:
        completed = run_pandoc(args, cwd=project_root)
    except PandocExecutionError:
        with suppress(FileNotFoundError):
            output_path.unlink()
        raise
    return completed.stdout, completed.stderr


def build_project(request: BuildRequest) -> BuildResult:
    """Build the requested project outputs."""
    normalized_root = request.project_root.expanduser().resolve()
    requested_formats = tuple(dict.fromkeys(request.output_formats))
    if not requested_formats:
        requested_formats = (BuildFormat.EPUB,)

    validation_result = validate_project(normalized_root)
    if not validation_result.is_valid:
        message = "Build blocked by validation errors."
        raise BuildValidationError(
            message,
            validation_result=validation_result,
        )

    try:
        ensure_pandoc_available()
    except PandocNotFoundError as exc:
        raise PandocNotFoundError(
            str(exc),
            validation_result=validation_result,
        ) from exc

    config = load_project_config(normalized_root)
    output_dir_name = _get_output_dir_name(config)
    output_dir = resolve_output_dir(normalized_root, output_dir_name)
    output_dir.mkdir(parents=True, exist_ok=True)

    book_slug = slugify_title(config.title)
    warnings: list[str] = []
    output_files: list[Path] = []
    completed_formats: list[BuildFormat] = []
    stdout_parts: list[str] = []
    stderr_parts: list[str] = []

    for build_format in requested_formats:
        output_path = _build_output_path(
            output_dir=output_dir,
            slug=book_slug,
            build_format=build_format,
        )

        try:
            stdout, stderr = _build_single_format(
                build_format=build_format,
                config=config,
                chapters=validation_result.chapters,
                output_path=output_path,
            )
        except PandocExecutionError as exc:
            message = f"Failed to build {build_format.value.upper()}."
            raise BuildError(
                message,
                command=exc.command,
                returncode=exc.returncode,
                stdout=exc.stdout,
                stderr=exc.stderr,
                validation_result=validation_result,
            ) from exc

        stdout_parts.append(stdout)
        stderr_parts.append(stderr)
        output_files.append(output_path)
        completed_formats.append(build_format)

        if build_format is BuildFormat.EPUB and find_epubcheck() is not None:
            try:
                run_epubcheck(output_path, cwd=normalized_root)
            except EpubcheckExecutionError as exc:
                warnings.append(_format_epubcheck_warning(exc))

    message = f"Built {len(output_files)} output file(s)."
    return BuildResult(
        success=True,
        project_root=normalized_root,
        validation_result=validation_result,
        requested_formats=requested_formats,
        completed_formats=tuple(completed_formats),
        output_files=tuple(output_files),
        message=message,
        warnings=tuple(warnings),
        stdout="\n".join(part for part in stdout_parts if part),
        stderr="\n".join(part for part in stderr_parts if part),
    )


__all__ = [
    "build_project",
    "render_epub_pandoc_args",
    "render_pdf_pandoc_args",
    "resolve_output_dir",
    "slugify_title",
]
