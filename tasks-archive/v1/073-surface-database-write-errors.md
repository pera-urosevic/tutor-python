# Surface database write errors and stop the regenerate loop [DONE]

## Description

`save_story` and `put_gloss` catch `sqlite3.Error`, log it, and return `None`, so callers cannot tell that nothing was persisted. `_generate` and `_gloss` still mark the status `"ready"`, and `GET /api/story` starts a new generation whenever the story is missing and the status is not `"error"` - so a failed save causes a full regeneration on every page load. Let database errors reach the caller, set the status to `"error"` when persisting fails, and never start a generation from a `"ready"` state that has no story.

## Files

- `backend/db.py` (`save_story`, `put_gloss`, `Database.__init__`)
- `backend/web/service.py` (`StoryGenerator._generate`, `_gloss`)
- `backend/web/api.py` (`GET /api/story`)
- `tests/test_db.py`
- `tests/web/test_story_flow.py`

## Checklist

- [x] Let `sqlite3.Error` from `save_story` and `put_gloss` propagate instead of returning `None` (check: no `except sqlite3.Error` around the writes remains)
- [x] Set the generator status to `"error"` when persisting a story or gloss fails (check: a test that forces a save failure observes status `"error"`)
- [x] Do not start a generation from a `"ready"` state that has no story (check: repeated requests do not spawn new generation threads)
- [x] Add regression tests for the failed-save loop (check: the new tests pass)

## Verification

- Command: `uv run pytest tests/test_db.py tests/web/test_story_flow.py && uv run ruff check . && uv run ruff format --check . && uv run pyright .`
- Expect: `exit 0`
- Manual: `none`

## Notes

- Reproduce the original bug by holding a write transaction on another connection: the save must surface `database is locked` rather than disappear.
- Lock handling itself is covered by task 074; do not hide errors there either.
- Only the user may add `# type: ignore` or similar comments.
- Removed the `sqlite3.Error` catches from `save_story` and `put_gloss` in `backend/db.py`; the generator's existing `except Exception` now sets status `"error"` when persisting fails. `GET /api/story` only starts generation from `"idle"`. Added propagation tests (closed connection, locked write) and web regression tests (save failure reports `"error"` without restarting; ready-without-story does not restart). `Database.__init__` error handling was left to task 085.
- `uv run pytest tests/test_db.py tests/web/test_story_flow.py && uv run ruff check . && uv run ruff format --check . && uv run pyright .` → exit 0 (29 passed; ruff, format and pyright clean).
