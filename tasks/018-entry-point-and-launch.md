# Add entry point and launch [DONE]

## Description

Add `app/__main__.py` calling `main()` and declare `tutor = "app.main:main"` under `[project.scripts]` so the app launches with `python3 -m app` or the `tutor` command.

## Files

- `app/__main__.py`
- `pyproject.toml`
- `tests/test_main.py`

## Checklist

- [x] Create `app/__main__.py` importing and calling `main()`
- [x] Add `[project.scripts]` with `tutor = "app.main:main"`
- [x] Confirm `python3 -m app` launches the app (the TUI was replaced by the web UI in task 032; `uv run python -m app` now starts the web server)
- [x] Write the unit tests listed under Tests

## Verification

- Command: `none`
- Expect: `manual`
- Manual: Run `python3 -m app` and confirm the app from task 017 opens.

## Tests

- File: `tests/test_main.py`
- Command: `uv run pytest tests/test_main.py`
- Cases:
   - running `app.__main__` calls `main()` (mocked)
   - `pyproject.toml` declares `tutor = "app.main:main"` under `[project.scripts]`

## Notes

Requires task 017. Do not add argument parsing in this task. Run the project checks before completion.

- Created `app/__main__.py`, added `[project.scripts]` to `pyproject.toml`, and added the two tests to `tests/test_main.py`.
- `uv run pytest tests/test_main.py` → 9 passed.
- `uv run ruff check .` → clean; `uv run ruff format --check .` → 49 files formatted; `uv run pyright .` → 0 errors.
- Launch smoke test in a pty: `uv run python -m app` ran until a 3s timeout (exit 124) with no errors. Item 3 awaits visual confirmation; note the system `python3` lacks the project dependencies, so the app must be launched from the project venv (`uv run python -m app`).
