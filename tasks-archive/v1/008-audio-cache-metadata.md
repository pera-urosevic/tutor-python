# Store audio cache metadata [DONE]

## Description

Add `get_audio_path(cache_key)` and `put_audio(...)` to `Database` so synthesized audio files are indexed by their content hash and can be reused across sessions.

## Files

- `app/db.py`
- `tests/test_db.py`

## Checklist

- [x] Add `put_audio(cache_key, path, text, voice, engine)` with `INSERT OR REPLACE`
- [x] Add `get_audio_path(cache_key)` returning `str | None`
- [x] Confirm an unknown key returns `None`
- [x] Unit tests in `tests/test_db.py` (backfilled by `tasks/backfill-tests.md`)

## Verification

- Command: `python3 -c "import pathlib, tempfile; from app.db import Database; db = Database(pathlib.Path(tempfile.mkdtemp()) / 't.db'); assert db.get_audio_path('missing') is None; db.put_audio('k', '/tmp/a.wav', 'hola', 'v', 'piper'); assert db.get_audio_path('k') == '/tmp/a.wav'; db.close()"`
- Expect: `exit 0`
- Manual: `none`

## Tests

- File: `tests/test_db.py`
- Command: `uv run pytest tests/test_db.py`
- Cases:
  - an unknown cache key returns `None`
  - `put_audio()`/`get_audio_path()` round-trip
  - storing the same key again replaces the path

## Notes

Do not store audio blobs in SQLite; only the path and metadata. Run the project checks before completion.

- Item 1: added `Database.put_audio` in `app/db.py` (`INSERT OR REPLACE` into `audio` + commit). Verified with `.venv/bin/python -c "...put_audio('k', ...); assert row..."` → exit 0. Note: `/usr/bin/python3` lacks pydantic, so the project `.venv` interpreter was used.
- Item 2: added `Database.get_audio_path` in `app/db.py` (`SELECT path FROM audio WHERE cache_key = ?`, returns `str | None`). Verified with the task command via `uv run python` → exit 0 (includes the unknown-key `None` check).
- Item 3: confirmed `get_audio_path('missing')` returns `None` via `uv run python -c "..."` → exit 0. Project checks: `uv run ruff check .`, `uv run ruff format --check .`, `uv run pyright .` → all pass (0 errors, 0 warnings).
