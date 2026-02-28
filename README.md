# Inkspire

Inkspire is a local-first writing studio for authors.

> [!NOTE]
> Inkspire is still under heavy development. There is not yet a usable
> end-user application here; the repository currently contains early v0.1
> foundation work only.

Current focus is the v0.1 core workflow: project scaffolding, manuscript
discovery, validation, and Pandoc-powered builds. The full TUI workflow is
still in progress.

## Development Setup

Install dependencies with `uv`:

```bash
uv sync --all-groups
```

Useful development commands:

```bash
poe format
poe ruff
poe mypy
poe test
poe pre
```

Current implementation status:

1. `inkspire init` creates a new project scaffold.
2. `inkspire validate` validates project structure and manuscript rules.
3. `inkspire build` validates first, then builds EPUB by default and can also
   attempt PDF output.
4. Core config, scaffold, recent-projects, discovery, validation, and build
   layers are implemented and covered by tests.
5. Bare `inkspire` is wired for future TUI dispatch, but the TUI itself is not
   implemented yet.

Implemented v0.1 capabilities today:

1. Flat `NN-slug.md` chapter discovery from `manuscript/`.
2. Validation for missing manuscript directories, missing numbered chapters,
   duplicate or gapped numbering, empty chapter files, invalid H1 placement,
   stray markdown warnings, and required build inputs.
3. Deterministic Pandoc argument rendering and build execution for EPUB and
   optional PDF output.
4. CLI validation/build output with warnings, errors, and correct exit codes.

Not implemented yet:

1. Real Textual project UI.
2. Draft recovery.
