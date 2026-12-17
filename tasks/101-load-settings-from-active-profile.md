# Load settings from the active profile [DONE]

## Description

Replace the TOML/environment configuration source with the database. `TUTOR_DB_PATH` becomes the only environment setting; every other `Settings` field is read from the active profile. Introduce a mutable settings holder that can be refreshed after profile mutations, import the legacy config once during the first migration, and stop exiting at startup when AI settings are blank.

## Files

- `backend/config.py`
- `backend/web/app.py`
- `tests/test_config.py`
- `tests/web/test_app.py`

## Checklist

- [x] Reduce bootstrap config to `TUTOR_DB_PATH` and load all other fields from the active profile (check: a test sets `TUTOR_TARGET_LANG` after migration and observes no change)
- [x] Add a `SettingsStore` holder with a refresh method (check: a test changes the active row, refreshes, and observes the new `Settings`)
- [x] On first migration import the legacy TOML/env config as `Default`; on later runs ignore it and leave `~/.config/tutor/config.toml` untouched (check: a test imports once, edits the TOML, and still reads DB values)
- [x] Stop calling `validate_ai_settings` at startup and drop the `SystemExit`; endpoints that need AI config return a clear 4xx instead (check: the app starts with a blank-AI profile and a story request returns 4xx)
- [x] Update the config and app tests (check: `uv run pytest tests/test_config.py tests/web/test_app.py` exits 0)

## Verification

- Command: `uv run pytest tests/test_config.py tests/web/test_app.py && uv run ruff check . && uv run ruff format --check . && uv run pyright .`
- Expect: `exit 0`
- Manual: `none`

## Notes

- Reverses task 078's fail-fast startup behavior by explicit user decision. Task 082's environment read timing no longer applies to non-DB fields.
- `config.toml` and `TUTOR_*` variables are ignored after the one-time import; do not delete the user's file.
- `Settings.__post_init__` validation stays for values read from a profile.
- Keep `Settings.ai_key` out of `repr` and logs.
- Only the user may add `# type: ignore` or similar comments.
- Applied: `backend/config.py` now bootstraps from `TUTOR_DB_PATH` only (`bootstrap_db_path`, default `~/.local/share/tutor/tutor.db`); `Settings` no longer reads `AI_API_URL`/`AI_API_KEY` at construction and expands `~` in `db_path`; added `legacy_settings(db_path)` for the one-time TOML/env import (AI env vars included, TOML `ai_key`/`db_path` skipped) and `SettingsStore` with `open(db_path)` and `refresh()` that seeds `Default` from the legacy config on the first migration, otherwise ignores it, and reloads the active profile. `backend/web/app.py` puts the store on `application.state.settings_store` and `main()` no longer calls `validate_ai_settings` or raises `SystemExit`. `backend/web/api.py` guards `/api/story/regenerate`, `/api/story/upload` and `/api/translation/check` with a `require_ai_settings` dependency returning `400` with the missing-field detail. `validate_ai_settings` now names `ai_url`/`ai_key` and points at a profile instead of `config.toml`.
- Tests: rewrote `tests/test_config.py` (DB bootstrap, one-time import, env ignored after migration, untouched TOML, store refresh/re-seed, main without AI config, key hidden from repr) and added blank-AI `400` and configured-AI `200` cases to `tests/web/test_app.py`. Because the 4xx guard changes endpoint behavior, the shared fixtures in `tests/web/conftest.py`, `test_api_mutations.py`, `test_api_read.py`, `test_story_flow.py` and `test_story_upload.py` now build clients with `ai_url`/`ai_key`.
- Checks: `uv run pytest` → 240 passed; `uv run ruff check .` → passed; `uv run ruff format --check .` → 137 files formatted; `uv run pyright .` → 0 errors, 0 warnings.
- `PLAN.md` was left untouched; documentation is task 104.
