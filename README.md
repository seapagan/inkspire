## Inkspire

Inkspire is a local-first writing studio for authors.

## Development Setup

Install dependencies with `uv`:

```bash
uv sync --all-groups
```

Useful development commands:

```bash
poe ruff
poe mypy
poe test
```

Current implementation status:

1. `inkspire init` creates a new project scaffold.
2. Bare `inkspire` is wired for future TUI dispatch, but the TUI itself is not
   implemented yet.
