# Fail fast on a broken database [DONE]

## Description

`Database.__init__` catches `sqlite3.Error` around the version check and schema creation, then continues with the broken connection. With a non-SQLite file the constructor succeeds, `list_stories()` logs and returns `[]`, and every later operation fails silently. Re-raise initialization errors, close the connection, and fail fast.

## Files

- `backend/db.py` (`Database.__init__`)
- `tests/test_db.py`

## Checklist

- [x] Re-raise initialization errors after closing the connection (check: constructing `Database` on a non-SQLite file raises)
- [x] Add a regression test with an invalid database file (check: the test asserts the error and that no connection is leaked)
- [x] Keep normal initialization and migrations working (check: existing DB tests pass)

## Verification

- Command: `uv run pytest tests/test_db.py && uv run ruff check . && uv run ruff format --check . && uv run pyright .`
- Expect: `exit 0`
- Manual: `none`

## Notes

- The PRAGMA setup now sits inside the initialization `try`; on `sqlite3.Error` the connection is closed and the error re-raised.
- `test_invalid_database_file_raises_and_closes_connection` writes a non-SQLite file, tracks the opened connection, and asserts `DatabaseError` plus a closed connection.
- `uv run pytest tests/test_db.py && uv run ruff check . && uv run ruff format --check . && uv run pyright .` → exit 0.
- Coordinate with task 073, which changes the error handling of the write methods on the same class.
- Only the user may add `# type: ignore` or similar comments.
