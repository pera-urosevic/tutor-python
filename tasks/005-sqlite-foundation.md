# Add SQLite foundation [DONE]

## Description

Add `app/db.py` with a `Database` class that opens a SQLite connection, creates the `stories`, `glosses`, and `audio` tables from PLAN.md on first use, and tracks schema versions with `PRAGMA user_version`.

## Files

- `app/db.py`
- `tests/test_db.py`

## Checklist

- [x] Implement `Database(path)` opening a connection and a `close()` method
- [x] Create the three tables exactly as specified in PLAN.md
- [x] Guard schema creation on `PRAGMA user_version` and set it to `1` afterward
- [x] Confirm a fresh temporary database initializes cleanly
- [x] Unit tests in `tests/test_db.py` (backfilled by `tasks/backfill-tests.md`)

## Verification

- Command: `python3 -c "import pathlib, tempfile; from app.db import Database; p = pathlib.Path(tempfile.mkdtemp()) / 't.db'; db = Database(p); db.close(); print('ok')"`
- Expect: `output contains ok`
- Manual: `none`

## Tests

- File: `tests/test_db.py`
- Command: `uv run pytest tests/test_db.py`
- Cases:
  - a fresh database creates the `stories`, `glosses`, and `audio` tables
  - `PRAGMA user_version` is set to `1`
  - reopening an existing database is idempotent and keeps its data
  - `close()` releases the connection

## Notes

Use the stdlib `sqlite3` module; no ORM. Keep the connection handling explicit and typed for strict pyright. Run the project checks before completion.

- Created `app/db.py` with `Database(path)` opening `sqlite3.connect(path)` and `close()`. Ran the task command → printed `ok`.
- Added `_SCHEMA` with the `stories`, `glosses`, `audio` DDL copied verbatim from PLAN.md and ran it via `executescript` in `__init__`. Verified the three tables exist in a fresh temp DB → printed `ok`.
- Guarded schema creation on `PRAGMA user_version < 1`, set it to `1` and committed afterward. Verified fresh DB has `user_version == 1` and reopening it works → printed `ok`.
- Ran the task command on a fresh temp DB → printed `ok`. Fixed a ruff I001 (import spacing) in `app/db.py`; `ruff check .`, `ruff format --check .`, and `pyright --pythonpath .venv/bin/python .` all pass.
