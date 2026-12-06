# Bootstrap app package [DONE]

## Description

Create the `app` package and its `widgets` subpackage so later modules have a home, and declare the runtime dependencies from PLAN.md in `pyproject.toml`.

## Files

- `app/__init__.py`
- `app/widgets/__init__.py`
- `pyproject.toml`

## Checklist

- [x] Create `app/__init__.py` and `app/widgets/__init__.py` as empty files
- [x] Add `textual`, `langchain`, `langchain-core`, `langchain-openai`, `pydantic`, `sounddevice`, and `numpy` to `[project].dependencies`
- [x] Confirm both packages import

## Verification

- Command: `python3 -c "import app, app.widgets"`
- Expect: `exit 0`
- Manual: `none`

## Notes

Keep `requires-python = ">=3.15"` and the existing ruff/pyright settings unchanged. Run `ruff check .`, `ruff format --check .`, and `pyright .` before completion.

Applied 2026-12-06: created empty `app/__init__.py` and `app/widgets/__init__.py`; ran `python3 -c "import app, app.widgets"` → exit 0.

Applied 2026-12-06: added the seven runtime dependencies to `[project].dependencies` in `pyproject.toml`; `python3 -c "import app, app.widgets"` → exit 0; `ruff check .` → passed; `ruff format --check .` → passed; `uvx pyright .` → 0 errors (pyright not installed locally).

Applied 2026-12-06: confirmed both packages import; `python3 -c "import app, app.widgets"` → exit 0; `ruff check .` → passed; `ruff format --check .` → passed; `uvx pyright .` → 0 errors.
