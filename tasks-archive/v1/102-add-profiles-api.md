# Add profiles API [DONE]

## Description

Add REST endpoints for managing profiles under `/api/profiles`. The API never returns `ai_key`; it reports whether a key is set, and an empty key on update keeps the stored one. Every mutation refreshes the shared settings holder so changes apply immediately, and activating a profile keeps exactly one active row.

## Files

- `backend/web/api.py`
- `backend/web/app.py`
- `tests/web/test_profiles_api.py`

## Checklist

- [x] Add Pydantic request/response models that expose `has_key` instead of `ai_key` (check: a test asserts the key is absent from every response body)
- [x] Add `GET /api/profiles`, `POST /api/profiles`, `PUT /api/profiles/{id}`, `DELETE /api/profiles/{id}` and `POST /api/profiles/{id}/activate` (check: tests cover success, 404 for unknown ids, 409 for duplicate names and 422 for invalid values)
- [x] Keep the stored key when the update payload sends an empty key, and enforce a single active profile on activate (check: tests assert the old key is retained and exactly one row is active)
- [x] Refresh the settings holder after each mutation (check: a test activates another profile and observes the changed settings immediately)
- [x] Allow deleting the active/last profile and re-seed an active `Default` from defaults (check: a test deletes the only profile and gets a new active one)
- [x] Run the profiles API tests (check: `uv run pytest tests/web/test_profiles_api.py` exits 0)

## Verification

- Command: `uv run pytest tests/web/test_profiles_api.py tests/web/test_api_mutations.py && uv run ruff check . && uv run ruff format --check . && uv run pyright .`
- Expect: `exit 0`
- Manual: `none`

## Notes

- Keep the existing router-level origin and request-size dependencies on the new mutations.
- Validate `direction`, `level` and `llm_timeout` through the same rules as `Settings`.
- Per the chosen behavior, deleting the active profile re-seeds `Default` even when other profiles remain. Confirm before `develop` if you would rather activate an existing profile instead.
- Do not log the API key or include it in error details.
- Only the user may add `# type: ignore` or similar comments.

- Confirmed with the user: deleting the active profile re-seeds `Default` even when other profiles remain (an existing `Default` is activated; otherwise one is created from `Settings` defaults).
- Applied: `backend/web/api.py` adds `ProfileResponse` (exposes `has_key`, never `ai_key`) and `ProfileRequest` (blank names rejected, every `Settings` field optional, `ai_key` defaults to empty), `merged_profile_settings` (overlays the payload and validates through `Settings` so bad `direction`/`level`/`llm_timeout` return `422`) and `reseed_default_profile`. The five `/api/profiles` routes sit on the existing router, so the origin and request-size dependencies still apply. `POST` returns `201` and stays inactive unless no active row exists; `PUT` keeps the stored key when the payload key is empty; `DELETE` returns the remaining profiles and re-seeds an active `Default` when the active row is gone; `activate` relies on the database's single-active transaction. Every mutation refreshes `app.state.settings_store`.
- Existing endpoints now read settings through a `current_settings` dependency backed by the shared holder, so a profile change applies without a restart; `create_api_router`'s signature is unchanged for direct callers and `backend/web/app.py` needed no change.
- Tests: new `tests/web/test_profiles_api.py` (23 tests) covers key redaction in every response body, success/404/409/422, key retention and replacement, exactly one active row, immediate settings refresh, delete/re-seed, foreign origin and oversized bodies.
- Checks: `uv run pytest tests/web/test_profiles_api.py tests/web/test_api_mutations.py` → 45 passed; `uv run pytest` → 263 passed; `uv run ruff check .` → passed; `uv run ruff format --check .` → 138 files formatted; `uv run pyright .` → 0 errors, 0 warnings.
- `PLAN.md` was left untouched; documentation is task 104.
