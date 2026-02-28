"""Project scaffold creation for Inkspire."""

from __future__ import annotations

from contextlib import suppress
from importlib.resources import files
from pathlib import Path
from string import Template

from .errors import ProjectExistsError, ProjectSafetyError, RecentProjectsError
from .project_config import create_project_config, save_project_config
from .recent_projects import register_recent_project


def ensure_safe_project_target(path: Path, *, overwrite: bool = False) -> Path:
    """Validate and normalize a scaffold target directory."""
    normalized = path.expanduser().resolve()
    if normalized.exists() and not normalized.is_dir():
        message = "Project target exists and is not a directory."
        raise ProjectSafetyError(message)
    if normalized.exists() and any(normalized.iterdir()) and not overwrite:
        message = "Project target already exists and is not empty."
        raise ProjectExistsError(message)
    return normalized


def _template_path(name: str) -> Path:
    template_root = files("inkspire").joinpath("templates")
    return Path(str(template_root.joinpath(name)))


def copy_or_render_template(
    template_name: str,
    destination: Path,
    context: dict[str, str] | None = None,
) -> None:
    """Copy a template file, rendering placeholders when requested."""
    template_root = files("inkspire").joinpath("templates")
    template_text = template_root.joinpath(template_name).read_text(
        encoding="utf-8"
    )
    content = template_text
    if context is not None:
        content = Template(template_text).safe_substitute(context)
    destination.write_text(content, encoding="utf-8")


def write_project_templates(
    project_root: Path,
    context: dict[str, str],
) -> None:
    """Create scaffold files from bundled templates."""
    manuscript_dir = project_root / "manuscript"
    dist_dir = project_root / "dist"
    manuscript_dir.mkdir(parents=True, exist_ok=True)
    dist_dir.mkdir(parents=True, exist_ok=True)

    copy_or_render_template(
        "metadata.yml",
        project_root / "metadata.yml",
        context,
    )
    copy_or_render_template(
        "epub.css",
        project_root / "epub.css",
    )
    copy_or_render_template(
        "chapters/01-prologue.md",
        manuscript_dir / "01-prologue.md",
        context,
    )
    copy_or_render_template(
        "chapters/02-chapter-one.md",
        manuscript_dir / "02-chapter-one.md",
        context,
    )


def create_project(
    path: Path,
    *,
    title: str,
    author: str,
    language: str = "en-GB",
    rights: str = "",
    overwrite: bool = False,
) -> Path:
    """Create a new Inkspire project scaffold."""
    project_root = ensure_safe_project_target(path, overwrite=overwrite)
    project_root.mkdir(parents=True, exist_ok=True)

    config = create_project_config(
        project_root,
        title=title,
        author=author,
        language=language,
        rights=rights,
    )
    save_project_config(config)
    write_project_templates(
        project_root,
        {
            "title": title,
            "author": author,
            "language": language,
            "rights": rights,
        },
    )

    with suppress(RecentProjectsError):
        register_recent_project(project_root)

    return project_root


__all__ = [
    "copy_or_render_template",
    "create_project",
    "ensure_safe_project_target",
    "write_project_templates",
]
