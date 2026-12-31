# Load or generate the startup story [DONE]

## Description

Replace the sample story in `TutorApp` with the real startup flow: load the latest story from SQLite, generate and save a new one through `generate_story` when the database is empty, and bind a key to regenerate on demand or after a failure.

## Files

- `app/main.py`
- `tests/test_main.py`

## Checklist

- [x] On mount, load `latest_story()` and show it when present
- [x] Otherwise generate a story with `generate_story(load_config())` and persist it
- [x] Bind a key to generate and save a fresh story
- [x] Show a toast and keep the previous story when generation fails
- [x] Write the unit tests listed under Tests

## Verification

- Command: `none`
- Expect: `manual`
- Manual: Delete the database, launch the app with a local model running, and confirm a story is generated and saved; relaunch and confirm it is loaded from SQLite without calling the model.

## Tests

- File: `tests/test_main.py`
- Command: `uv run pytest tests/test_main.py`
- Cases (LLM and database mocked):
  - `latest_story()` is shown on mount when present, without calling the model
  - an empty database generates a story and saves it
  - the regenerate key generates and saves a fresh story
  - a generation failure shows a toast and keeps the previous story

## Notes

Requires tasks 006, 010, and 017. Do not remove the temporary sample until the real flow works. Run the project checks before completion.

- `app/main.py`: on mount, a thread worker shows `Database.latest_story()` when present and otherwise generates with `generate_story(self.settings)` and saves it. `r` regenerates and saves; failures toast and keep the current story. `SAMPLE_STORY` moved to `tests/test_main.py`.
- `tests/test_main.py`: added tests for load-without-model, empty-DB generate-and-save, regenerate key, and failure-keeps-story. `uv run pytest tests/test_main.py` → 34 passed; `uv run pytest` → 114 passed.
- `ruff check .` and `ruff format --check .` → clean; `uv run pyright .` → 0 errors (bare `pyright .` cannot resolve the project venv).
- Manual end-to-end check (delete DB, launch with a local model, relaunch without the model) confirmed by the user.
