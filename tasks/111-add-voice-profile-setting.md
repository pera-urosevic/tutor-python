# Add voice profile setting

## Description

Add a `voice` field to settings and profiles so sentence audio can pass a voice name to the `tts` command. The default is `"default"`; values are trimmed and blank values are rejected. Bump the SQLite schema to version 3 with a migration that adds the column to existing `profiles` rows, expose the field in the Profiles API, and add it to the Profiles page form and details list.

## Files

- `backend/config.py`
- `backend/db.py`
- `backend/web/api.py`
- `tests/test_config.py`
- `tests/test_db.py`
- `tests/web/test_profiles_api.py`
- `frontend/src/api.ts`
- `frontend/src/api.test.ts`
- `frontend/src/components/Profiles.tsx`
- `frontend/src/components/Profiles.test.tsx`
- `frontend/src/test/fixtures.ts`
- `frontend/src/App.test.tsx`
- `PLAN.md`
- `README.md`

## Checklist

- [x] Add `voice: str = "default"` to `Settings`, trim it in `__post_init__`, and raise when it is blank (check: `tests/test_config.py` covers the default, TOML/env import, and blank rejection)
- [x] Bump `SCHEMA_VERSION` to 3 and migrate existing databases by adding `voice TEXT NOT NULL DEFAULT 'default'` to `profiles` (replace the unconditional `executescript(_PROFILES_SCHEMA)` with per-version steps) and include `voice` in profile read/create/update mappings (check: `tests/test_db.py` covers fresh v3 schema, v1→v3 and v2→v3 migrations with existing profiles getting `"default"`, and profile round-trip)
- [x] Add `voice` to `ProfileResponse`/`ProfileRequest`/`merged_profile_settings` with trimmed non-blank validation returning 422 (check: `tests/web/test_profiles_api.py` covers default value, update, and blank rejection)
- [x] Add `voice` to the `ProfileResponse`/`ProfileRequest` types and strict parser in `api.ts`, and add a "Voice" text input and details row to `Profiles.tsx` (check: `api.test.ts` and `Profiles.test.tsx` cover rendering, editing, and submitting voice; fixtures include the new field)
- [x] Update the profiles/configuration sections of `PLAN.md` and `README.md` for `voice` (check: both mention the default `"default"` and non-empty validation)
- [x] Run the checks (check: `uv run pytest && uv run ruff check . && uv run ruff format --check . && uv run pyright . && pnpm -C frontend run test && pnpm -C frontend run typecheck && pnpm -C frontend run lint` all exit 0)

## Verification

- Command: `uv run pytest && uv run ruff check . && uv run ruff format --check . && uv run pyright . && pnpm -C frontend run test && pnpm -C frontend run typecheck && pnpm -C frontend run lint`
- Expect: `exit 0`
- Manual: open the Profiles page, edit a profile, confirm the Voice field shows `default`, change it, save, reload, and confirm the new value persists.

## Notes

- This task is a dependency of task 112 (sentence audio generation); do not add audio synthesis or playback here.
- Keep `voice` as a plain string; do not validate against a fixed list of voice names.
- Existing profiles and the seeded Default profile must get `"default"` via the column default/migration, not a reseed.
- The legacy TOML/env import loop already walks `Settings` fields, so `voice` should import from config/`TUTOR_VOICE` automatically; add tests rather than special-casing it.
- Do not edit completed task files in `tasks/`; they are history.
- Item 1: added `voice` (default `"default"`, trimmed, blank raises `ValueError`) in `backend/config.py`; `uv run pytest tests/test_config.py` passed (40 passed).
- Item 2: bumped `SCHEMA_VERSION` to 3 with per-version migration adding `profiles.voice`, included `voice` in profile mappings; `uv run pytest tests/test_db.py` passed (47 passed).
- Item 3: added `voice` to profile API request/response and merged settings; `uv run pytest tests/web/test_profiles_api.py` passed (26 passed).
- Item 4: added `voice` to frontend API types/strict parser and Profiles form/details with tests and fixtures; `pnpm -C frontend run test` passed (120 passed).
- Item 5: documented `voice` default and non-empty validation in `PLAN.md` and `README.md`; docs inspected manually.
- Item 6: full verification command passed: 276 backend tests, ruff check/format, pyright, 120 frontend tests, typecheck, and lint all exited 0.
