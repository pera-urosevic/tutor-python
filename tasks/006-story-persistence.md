# Persist stories [DONE]

## Description

Add `save_story(story)` and `latest_story()` to `Database`, storing `StoryPayload.model_dump_json()` in `stories.payload_json` so a generated story can be reloaded on the next launch.

## Files

- `app/db.py`
- `tests/test_db.py`

## Checklist

- [x] Add `save_story(story)` inserting title, both languages, the JSON payload, and a UTC timestamp
- [x] Add `latest_story()` returning the newest row as `StoryPayload | None`
- [x] Round-trip a sample story through a temporary database
- [x] Unit tests in `tests/test_db.py` (backfilled by `tasks/backfill-tests.md`)

## Verification

- Command: `python3 -c "import pathlib, tempfile; from app.db import Database; from app.schemas import StoryPayload; s = StoryPayload(title='t', target_lang='es', native_lang='en', sentences=[]); db = Database(pathlib.Path(tempfile.mkdtemp()) / 't.db'); db.save_story(s); assert db.latest_story() == s; db.close()"`
- Expect: `exit 0`
- Manual: `none`

## Tests

- File: `tests/test_db.py`
- Command: `uv run pytest tests/test_db.py`
- Cases:
  - `latest_story()` returns `None` on an empty database
  - a saved story round-trips through `save_story()`/`latest_story()`
  - the newest saved story wins

## Notes

Deserialize with `StoryPayload.model_validate_json`. Do not change the schema from task 005. Run the project checks before completion.

- Added `Database.save_story` to `app/db.py` inserting title, both languages, `model_dump_json()`, and a UTC `created_at`. Ran the item check with `.venv/bin/python` (system `python3` lacks pydantic) → exit 0. `ruff check`, `ruff format --check`, and `pyright` pass.
- Added `Database.latest_story` selecting the newest `payload_json` (`ORDER BY id DESC LIMIT 1`) and deserializing with `StoryPayload.model_validate_json`, returning `None` when empty. Ran the round-trip check with `.venv/bin/python` → exit 0. `ruff check`, `ruff format --check`, and `pyright` pass.
- Round-tripped a sample story through a temporary database with `.venv/bin/python` → exit 0. Full project checks (`ruff check .`, `ruff format --check .`, `pyright .`) pass.
