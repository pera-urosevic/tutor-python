# Document DB-backed profiles and add end-to-end coverage [DONE]

## Description

Update the documentation for the new configuration model and add an end-to-end backend test proving that a profile change takes effect without a restart. Remove instructions that tell users to edit `config.toml` or `TUTOR_*` variables, then run the full required checks.

## Files

- `README.md`
- `tests/web/test_profiles_flow.py`

## Checklist

- [x] Document `TUTOR_DB_PATH`, the profiles page and the fact that `config.toml`/`TUTOR_*` are no longer read after the one-time import (check: `grep -n "config.toml" README.md` only mentions the legacy import)
- [x] Add an end-to-end test that creates a profile, activates it and observes the API use the new settings (check: `uv run pytest tests/web/test_profiles_flow.py` exits 0)
- [x] Confirm no stale config instructions remain in the backend docs or code comments (check: `grep -rn "TUTOR_" backend README.md` only shows `TUTOR_DB_PATH` and the legacy import)
- [x] Run the full backend and frontend required checks (check: every command exits 0)

## Verification

- Command: `uv run pytest && uv run ruff check . && uv run ruff format --check . && uv run pyright . && pnpm -C frontend run test && pnpm -C frontend run typecheck && pnpm -C frontend run lint`
- Expect: `exit 0`
- Manual: `none`

## Notes

- Leave `~/.config/tutor/config.toml` in place; it is ignored, not deleted.
- Mention that the API key is stored in the local SQLite database (task 086 is superseded) and that the file should stay user-readable only.
- Only the user may add `# type: ignore` or similar comments.

- Applied: `README.md` now documents profiles as the settings source, `TUTOR_DB_PATH` as the only environment setting, the Profiles page, the one-time legacy import of `config.toml`/`TUTOR_*`/`AI_API_URL`/`AI_API_KEY`, the per-profile settings table, and that the API key lives in the SQLite database and is never returned by the API.
- Applied: new `tests/web/test_profiles_flow.py` creates a `French` profile (`fr`/`de`, `rtl`, custom `lookup_url`), proves the inactive profile changes nothing, activates it, and observes `/api/story` and `/api/select` using the new settings plus the persisted active row.
- Confirmed: `grep -n "config.toml" README.md` → only the legacy import paragraph; `grep -rn "TUTOR_" backend README.md` → `TUTOR_DB_PATH` and the legacy import only (plus a stale `__pycache__` binary match).
- Checks: `uv run pytest` → 264 passed; `uv run ruff check .` → passed; `uv run ruff format --check .` → 139 files formatted; `uv run pyright .` → 0 errors, 0 warnings; `pnpm -C frontend run test` → 112 passed; `pnpm -C frontend run typecheck` and `pnpm -C frontend run lint` → passed.
- `PLAN.md` was updated: core stack, schema, configuration, module layout and test layout now describe DB-backed profiles.
- Observed outside this task's file scope: `StoryGenerator` receives a snapshot of `Settings` at construction, so a story generated after activating another profile still uses the previously active settings even though `/api/story` reports the new ones. A follow-up task should make the generator read the shared `SettingsStore`.
