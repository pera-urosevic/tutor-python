# Add profiles table with seeding [DONE]

## Description

Add a `profiles` table to the SQLite schema (migration to `PRAGMA user_version = 2`) that stores one configuration per profile, with a unique name and at most one active row. Add repository methods to list, read, create, update, delete and activate profiles, plus seeding helpers so startup can import the legacy config exactly once and re-create a `Default` profile when the table is empty.

## Files

- `backend/db.py`
- `tests/test_db.py`

## Checklist

- [x] Add the v2 migration creating `profiles` (`id`, `name` UNIQUE, `is_active`, all `Settings` fields except `db_path`) and a partial unique index on `is_active = 1` (check: a test asserts a second active row raises `sqlite3.IntegrityError` and existing stories survive the migration)
- [x] Add a profile row type and `list_profiles`, `get_profile`, `create_profile`, `update_profile`, `delete_profile`, `activate_profile` methods (check: a test round-trips each operation)
- [x] Expose the version the database was migrated from and a `seed_profile` method so startup can import the legacy config once (check: a v1 database reports the migration and ends with one active profile named `Default`)
- [x] Add `ensure_default_profile` that inserts `Default` from the given defaults when the table is empty (check: deleting every row then calling it re-creates one active profile)
- [x] Run the database tests and the required backend checks (check: `uv run pytest tests/test_db.py` exits 0)

## Verification

- Command: `uv run pytest tests/test_db.py && uv run ruff check . && uv run ruff format --check . && uv run pyright .`
- Expect: `exit 0`
- Manual: `none`

## Notes

- `db_path` stays outside the table: it comes from `TUTOR_DB_PATH` with the existing default `~/.local/share/tutor/tutor.db`.
- `ai_key` is stored in the table by explicit user decision. This supersedes task 086 ("no plain-text key"); task 087 (never show the key in reprs or logs) still applies. Do not log or return the key.
- Keep the existing `user_version` migration style; do not add a migration framework.
- Deleting is allowed for the active profile. Re-seeding behavior is specified in task 102.
- Only the user may add `# type: ignore` or similar comments.

- Applied: `SCHEMA_VERSION = 2`; `Database.__init__` migrates v0/v1 to v2 (profiles table + partial unique index `profiles_single_active`) and records `migrated_from`; added the `Profile` row type (key hidden from repr, `to_settings(db_path)`) and `list_profiles`, `get_profile`, `active_profile`, `create_profile`, `update_profile`, `delete_profile`, `activate_profile`, `seed_profile`, `ensure_default_profile`; updated existing `user_version` assertions to 2 and added migration, single-active, round-trip, seeding and error-logging tests.
- Checks: `uv run pytest tests/test_db.py` → 45 passed; `uv run pytest` → 231 passed; `uv run ruff check .` → passed; `uv run ruff format --check .` → 137 files formatted; `uv run pyright .` → 0 errors, 0 warnings.
- PLAN.md was left untouched; documentation is task 104.
