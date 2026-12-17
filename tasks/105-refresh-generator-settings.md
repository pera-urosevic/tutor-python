# Make story generation use the active profile settings [DONE]

## Description

`StoryGenerator` is constructed with a snapshot of `Settings`, so after a profile is activated the API reports the new settings but the next generated or glossed story still uses the old ones. Make the generator read the active settings from the shared `SettingsStore` for each run so a profile change applies without a restart.

## Files

- `backend/web/service.py`
- `backend/web/app.py`
- `tests/web/test_profiles_flow.py`

## Checklist

- [x] Make `StoryGenerator` read the current settings from the shared `SettingsStore` at the start of each generation and glossing run instead of using a construction-time snapshot (check: a test activates a profile and the generated story uses the new target language)
- [x] Keep the existing direct `StoryGenerator(settings)` callers working, or update them to the new constructor (check: `uv run pytest tests/web/test_story_flow.py` exits 0)
- [x] Extend `tests/web/test_profiles_flow.py` with a generation flow that creates and activates a profile, regenerates a story, and observes the new settings in the generated payload (check: `uv run pytest tests/web/test_profiles_flow.py` exits 0)
- [x] Run the required backend checks (check: `uv run pytest && uv run ruff check . && uv run ruff format --check . && uv run pyright .` exits 0)

## Verification

- Command: `uv run pytest tests/web/test_profiles_flow.py tests/web/test_story_flow.py && uv run ruff check . && uv run ruff format --check . && uv run pyright .`
- Expect: `exit 0`
- Manual: `none`

## Notes

- Reproduction: start an app whose active profile is `es`/`en`, activate a profile with `target_lang = "fr"`, then `POST /api/story/regenerate`. `GET /api/story` reports `fr`, but the generation thread observed `es`.
- Generation and glossing run in a background thread: read the settings once at the start of each run so a single run never mixes values from two profiles.
- Do not log the API key and keep it out of reprs.
- Only the user may add `# type: ignore` or similar comments.

- Applied: `StoryGenerator` now takes an optional `SettingsStore`, and `_current_settings()` reads the active profile once at the start of each `_generate`/`_gloss` run; `create_app` passes its store, while direct `StoryGenerator(settings)` callers keep the old behavior.
- Applied: `tests/web/test_profiles_flow.py` adds `test_generation_after_activation_uses_the_new_profile_settings`, which activates a `French` (`fr`/`de`) profile, regenerates a story, polls `/api/story`, and asserts the generated payload carries the new language pair.
- Checks: `uv run pytest` → 265 passed; `uv run ruff check .` → passed; `uv run ruff format --check .` → 140 files formatted; `uv run pyright .` → 0 errors, 0 warnings.
- Unrelated pre-existing failure fixed with user approval: commit `9cc7053` changed the default `lookup_url` in `backend/config.py`, so `tests/test_config.py`, `README.md` and `PLAN.md` were updated to the new default before the full suite passed.
