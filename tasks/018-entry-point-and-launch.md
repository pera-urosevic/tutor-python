# Add entry point and launch

## Description

Add `app/__main__.py` calling `main()` and declare `tutor = "app.main:main"` under `[project.scripts]` so the app launches with `python3 -m app` or the `tutor` command.

## Files

- `app/__main__.py`
- `pyproject.toml`
- `tests/test_main.py`

## Checklist

- [ ] Create `app/__main__.py` importing and calling `main()`
- [ ] Add `[project.scripts]` with `tutor = "app.main:main"`
- [ ] Confirm `python3 -m app` launches the TUI
- [ ] Write the unit tests listed under Tests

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
