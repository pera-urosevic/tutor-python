# Project Agent Instructions

- Generated code in this repository must be checked before completion.
- Unit tests will be created for each feature
- The user alone may add `# type: ignore` and similar comments
- Project uses `uv`

## Required checks

Backend:

- Run `uv run pytest`
- Run `uv run ruff check .`
- Run `uv run ruff format --check .`
- Run `uv run pyright .`

Frontend (run `pnpm -C frontend install` first on a fresh clone):

- Run `pnpm -C frontend run test`
- Run `pnpm -C frontend run typecheck`
- Run `pnpm -C frontend run lint`

All commands must complete with no errors or warnings.

## Notes

- Follow the existing project configuration in `pyproject.toml`.
- Use `uv run` for all backend commands (tests, linting, type checking); bare `ruff`/`pyright` resolve to an interpreter without the project dependencies and fail.
- Keep generated code formatted with tabs and double quotes, as configured by Ruff.
- Rebuild the frontend with `pnpm -C frontend run build` after frontend changes so `backend/web/static/react/` serves the updated app; that build output is gitignored.
