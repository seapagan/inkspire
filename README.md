# Inkspire

Inkspire is a local-first writing studio for authors.

> [!NOTE]
> Inkspire is still under heavy development. There is not yet a usable
> end-user application here; the repository currently contains early v0.1
> foundation work only.

Current focus is the v0.1 foundation: project scaffolding, manuscript
discovery, and validation. Build output and the full TUI workflow are still in
progress.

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
3. Core config, scaffold, recent-projects, discovery, and validation layers
   are implemented and covered by tests.
4. Bare `inkspire` is wired for future TUI dispatch, but the TUI itself is not
   implemented yet.

Implemented v0.1 capabilities today:

1. Flat `NN-slug.md` chapter discovery from `manuscript/`.
2. Validation for missing manuscript directories, missing numbered chapters,
   duplicate or gapped numbering, empty chapter files, invalid H1 placement,
   stray markdown warnings, and required build inputs.
3. CLI validation output with warnings, errors, and correct exit codes.

Not implemented yet:

1. Pandoc build pipeline and `inkspire build`.
2. Real Textual project UI.
3. Draft recovery.
