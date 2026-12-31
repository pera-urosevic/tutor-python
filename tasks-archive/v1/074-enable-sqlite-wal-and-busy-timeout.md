# Enable SQLite WAL and a busy timeout [DONE]

## Description

Every database operation opens a new connection in rollback-journal mode, so a writer blocks readers and other writers, and the default 5 s timeout turns into an error that the save path currently swallows. `gloss_story` additionally constructs a new `Database` per missing token, each running `PRAGMA user_version`. Enable `journal_mode=WAL`, set `busy_timeout`, reuse connections where practical, and surface lock errors.

## Files

- `backend/db.py`
- `backend/web/service.py` (`gloss_story`)
- `tests/test_db.py`

## Checklist

- [x] Enable `PRAGMA journal_mode=WAL` and `PRAGMA busy_timeout` on database connections (check: a test asserts both pragmas)
- [x] Reuse one connection where the call pattern allows instead of opening one per operation (check: no per-token `Database` construction remains in `gloss_story`)
- [x] Surface lock errors instead of swallowing them (check: a locked-write test observes the error)
- [x] Run the DB tests (check: `uv run pytest tests/test_db.py` exits 0)

## Verification

- Command: `uv run pytest tests/test_db.py tests/web/test_gloss_lookup.py && uv run ruff check . && uv run ruff format --check . && uv run pyright .`
- Expect: `exit 0`
- Manual: `none`

## Notes

- SQLite connections are not shareable across threads by default; keep per-thread handling if the generator still runs in a thread.
- Coordinate the connection reuse with tasks 076 and 089 so the glossing loop gets one connection and one model.
- Only the user may add `# type: ignore` or similar comments.
- `Database.__init__` now runs `PRAGMA journal_mode = WAL` and `PRAGMA busy_timeout = 5000` (`BUSY_TIMEOUT_MS`) on every connection. `gloss_story` opens one `Database` per run and passes it to `chains.lookup_gloss`; `lookup_missing_gloss` stays as the one-shot helper until tasks 076/089 rework it.
- Lock errors stay visible on the write path (task 073 removed the catches in `save_story`/`put_gloss`); `test_locked_write_surfaces_error` observes `database is locked`. Read helpers still log-and-return defaults, but WAL no longer blocks readers behind a writer.
- `uv run pytest tests/test_db.py tests/web/test_gloss_lookup.py && uv run ruff check . && uv run ruff format --check . && uv run pyright .` → exit 0 (25 passed; ruff, format and pyright clean).
