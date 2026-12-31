# M1: Config + DB + key encryption [DONE]

## Description

Complete and verify the M1 vertical slice: settings defaults/validation, fresh normalized schema with `user_version` plumbing, WAL/FK/indexes, Fernet key file (`tutor2.key`) encryption, and profiles CRUD/active invariant.

## Files

- `backend/config.py`
- `backend/crypto.py`
- `backend/db.py`
- `backend/schemas.py`
- `tests/conftest.py`
- `tests/test_config.py`
- `tests/test_crypto.py`
- `tests/test_db.py`

## Checklist

- [x] Verify settings defaults, validation, `TUTOR_DB_PATH`, and `ai_url`/`ai_key` requirements
- [x] Verify fresh schema creation, idempotent `user_version`, WAL, foreign keys, and indexes
- [x] Verify key file path/`0600` mode, `enc:v1:` encrypt/decrypt round-trip, and no plaintext keys
- [x] Verify profile CRUD, key preservation on empty/omitted update, encryption, active-profile invariant, and `SettingsStore.refresh()` applying active changes without restart
- [x] Add/complete M1 tests and fix any failures

## Verification

- Command: `uv run pytest tests/test_config.py tests/test_crypto.py tests/test_db.py && uv run ruff check . && uv run pyright .`
- Expect: `exit 0`
- Manual: `none`

## Notes

No `config.toml` support and no legacy DB/key migration. Default DB is `~/.local/share/tutor/tutor2.db`; never touch the legacy database. Use temporary DBs in tests and do not add type suppressions.

- Item 1: `Settings.db_path` now validates defaults (`validate_default=True`) so the default path expands `~`; `uv run pytest tests/test_config.py` → 12 passed (plus ruff/pyright on touched files).
- Item 2: Added `tests/test_db.py` schema tests (fresh tables/`user_version`, WAL/FK/busy timeout, indexes, FK enforcement/cascade, idempotent reopen, future version rejection); `uv run pytest tests/test_config.py tests/test_crypto.py tests/test_db.py && uv run ruff check . && uv run pyright .` → exit 0 (23 passed).
- Item 3: Existing `tests/test_crypto.py` already covers sibling key path, `0600` mode, `enc:v1:` round-trip with persisted key, empty values, and plaintext rejection; key repr hiding covered in `tests/test_config.py`. Verified via full command (23 passed).
- Item 4: `Database.update_profile` now keeps the existing key when the provided key is empty; added profile CRUD, duplicate-name, encrypted-at-rest, key-preservation/rotation, single-active, activate, and ensure-active tests to `tests/test_db.py` (`SettingsStore.refresh()` covered in `tests/test_config.py`); task verification command → exit 0 (29 passed).
- Item 5: Formatted `tests/test_config.py` and `tests/test_db.py`; `uv run pytest && uv run ruff check . && uv run ruff format --check . && uv run pyright .` → exit 0 (50 passed, 0 errors).
