# Add SQLite foundation

## Description

Add `app/db.py` with a `Database` class that opens a SQLite connection, creates the `stories`, `glosses`, and `audio` tables from PLAN.md on first use, and tracks schema versions with `PRAGMA user_version`.

## Files

- `app/db.py`

## Checklist

- [ ] Implement `Database(path)` opening a connection and a `close()` method
- [ ] Create the three tables exactly as specified in PLAN.md
- [ ] Guard schema creation on `PRAGMA user_version` and set it to `1` afterward
- [ ] Confirm a fresh temporary database initializes cleanly

## Verification

- Command: `python3 -c "import pathlib, tempfile; from app.db import Database; p = pathlib.Path(tempfile.mkdtemp()) / 't.db'; db = Database(p); db.close(); print('ok')"`
- Expect: `output contains ok`
- Manual: `none`

## Notes

Use the stdlib `sqlite3` module; no ORM. Keep the connection handling explicit and typed for strict pyright. Run the project checks before completion.
