# Project Agent Instructions

- Generated Python code in this repository must be checked before completion.
- Unit tests will be created for each feature
- Only user can add `# type: ignore` and similar comments
- Project uses `uv`

## Required checks

- Run `ruff check .`
- Run `ruff format --check .`
- Run `pyright .`

All three commands must complete with no errors or warnings.

## Notes

- Follow the existing project configuration in `pyproject.toml`.
- Prefer the primary interpreter `/usr/bin/python3` for local execution and type checking.
- Keep generated code formatted with tabs and double quotes, as configured by Ruff.
