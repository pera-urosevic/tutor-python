# Remove the Textual TUI [DONE]

## Description

Make the web UI the only frontend: delete the Textual app, widgets, and their tests, remove the `textual` dependency, point the `tutor` script at the web app, and update the documentation.

## Files

- `app/main.py` (delete)
- `app/widgets/` (delete)
- `tests/test_main.py` (delete)
- `tests/widgets/` (delete)
- `app/__main__.py`
- `pyproject.toml`
- `uv.lock`
- `README.md`
- `PLAN.md`

## Checklist

- [x] Delete `app/main.py`, `app/widgets/`, `tests/test_main.py`, and `tests/widgets/` (check: `rg "app.widgets|textual" app tests` has no hits)
- [x] Remove `textual` from dependencies, point `tutor = "app.web.app:main"`, and update `app/__main__.py` to the web entry point (check: `pyproject.toml` and `app/__main__.py`)
- [x] Update `README.md` for web setup, `uv run tutor`, the local URL, mouse/keyboard interaction, and browser audio (check: no TUI or Textual references remain)
- [x] Update `PLAN.md` architecture and module layout sections to describe FastAPI/Jinja2/HTMX instead of Textual (check: `rg Textual PLAN.md` only matches intended history notes)
- [x] Run the full required checks (check: `uv run pytest`, `ruff check .`, `ruff format --check .`, and `pyright .` all pass)

## Verification

- Command: `uv run pytest`
- Expect: `exit 0`
- Manual: run `uv run tutor`, open `http://127.0.0.1:8000`, then select a word, look up a gloss, and play its pronunciation.

## Tests

- Command: `uv run pytest`
- Cases:
  - no test imports `textual` or `app.widgets`
  - `app.__main__` calls the web `main()` (mocked)
  - the existing core test suite still passes

## Notes

Do not remove `app/audio.py`: the web audio endpoint still uses Piper synthesis. Remove now-unused dependencies (for example `rich` if nothing else imports it). Make sure no import of `app.main` remains. Before completion run `uv run ruff check .`, `uv run ruff format --check .`, and `uv run pyright .`.

- Deleted `app/main.py`, `app/widgets/`, `tests/test_main.py`, `tests/widgets/`; `rg "app.widgets|textual" app tests` now has no hits.
- Removed `textual` from `pyproject.toml` and `uv.lock`; set `tutor = "app.web.app:main"` and `app/__main__.py` now imports `app.web.app.main`.
- Rewrote `README.md` for the web UI (setup, `uv run tutor`, `http://127.0.0.1:8000`, mouse/keyboard interaction, browser audio).
- Updated `PLAN.md` architecture, testing, module layout, dependencies, and links to FastAPI/Jinja2/HTMX.
- Also updated `tests/test_package.py` and `tests/web/test_app.py` (approved scope extension) and kept the `app.__main__` mocked-main test.
- `uv run pytest` → 111 passed, exit 0.
- `uv run ruff check .` → pass; `uv run ruff format --check .` → 64 files already formatted; `uv run pyright .` → 0 errors.
- Manual browser check confirmed by the user: `uv run tutor` serves the page, word selection/gloss lookup works, and pronunciation plays.
