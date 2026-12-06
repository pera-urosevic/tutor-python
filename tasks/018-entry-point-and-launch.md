# Add entry point and launch

## Description

Add `app/__main__.py` calling `main()` and declare `tutor = "app.main:main"` under `[project.scripts]` so the app launches with `python3 -m app` or the `tutor` command.

## Files

- `app/__main__.py`
- `pyproject.toml`

## Checklist

- [ ] Create `app/__main__.py` importing and calling `main()`
- [ ] Add `[project.scripts]` with `tutor = "app.main:main"`
- [ ] Confirm `python3 -m app` launches the TUI

## Verification

- Command: `none`
- Expect: `manual`
- Manual: Run `python3 -m app` and confirm the app from task 017 opens.

## Notes

Requires task 017. Do not add argument parsing in this task. Run the project checks before completion.
