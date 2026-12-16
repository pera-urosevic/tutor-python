# Project Agent Instructions

- Generated code in this repository must be checked before completion.
- Unit tests will be created for each feature
- The user alone may add `# type: ignore` and similar comments
- Project uses `uv`

## Required checks

Backend:

- Run `uv run pytest`
- Run `ruff check .`
- Run `ruff format --check .`
- Run `pyright .`

Frontend (run `pnpm -C frontend install` first on a fresh clone):

- Run `pnpm -C frontend run test`
- Run `pnpm -C frontend run typecheck`
- Run `pnpm -C frontend run lint`

All commands must complete with no errors or warnings.

## Notes

- Follow the existing project configuration in `pyproject.toml`.
- Prefer the primary interpreter `/usr/bin/python3` for local execution and type checking; use `uv run` for tests and dependency-related commands.
- Keep generated code formatted with tabs and double quotes, as configured by Ruff.
