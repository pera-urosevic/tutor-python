# Add story level config [DONE]

## Description

Add a `level` setting so the learner can choose the difficulty of generated stories. The allowed values are `beginner`, `intermediate`, `advanced`, `proficient`, and `fluent`; the default is `intermediate`. The level is passed into the story-generation prompt so the model writes at that level. Unknown values must fail fast instead of silently producing a story at the wrong level.

## Files

- `app/config.py`
- `app/chains.py`
- `tests/test_config.py`
- `tests/test_chains.py`
- `README.md`
- `PLAN.md`

## Checklist

- [x] Add `level: str = "intermediate"` to `Settings` and validate it is one of `beginner`, `intermediate`, `advanced`, `proficient`, `fluent`, raising `ValueError` otherwise (validate in `__post_init__` and again in `load_config()` after the TOML/env merges)
- [x] Add a `{level}` placeholder to `STORY_PROMPT` instructing the model to write the story at that level, and pass `settings.level` from `generate_story`
- [x] Document `level` in the README configuration example and settings table and in the `PLAN.md` configuration key list
- [x] Add config tests for the `intermediate` default, TOML and `TUTOR_LEVEL` overrides, and rejection of an unknown value
- [x] Add a chains test asserting the generated story prompt contains the configured level

## Verification

- Command: `uv run pytest tests/test_config.py tests/test_chains.py -q`
- Expect: `exit 0`
- Manual: `none`

## Notes

Values are case-sensitive lowercase strings, matching the `direction` convention. Do not map the levels to CEFR codes or invent per-level vocabulary lists: the level name is passed to the prompt as-is. Only story generation is affected; do not change `GLOSS_PROMPT`, schemas, SQLite, or audio behavior. Non-string TOML values continue to be ignored by the existing loader. Before completion run `uv run ruff check .`, `uv run ruff format --check .`, and `uv run pyright .`.

- Item 1: added `level: str = "intermediate"` to `Settings` and `_validate_level()` (`_LEVELS = ("beginner", "intermediate", "advanced", "proficient", "fluent")`) called from `__post_init__` and from `load_config()` after merging (setattr bypasses `__post_init__`); invalid values raise `ValueError` from both constructors.
- Item 2: `STORY_PROMPT` now includes `Aim for a {level} level.` and `generate_story` passes `settings.level`; reworded as a separate sentence so the existing `Write the story in German.` assertion stays valid.
- Item 3: added `level` to the README config example and settings table and to the `PLAN.md` configuration key list plus a validation note.
- Item 4: added the `level` default assertion plus TOML override, `TUTOR_LEVEL` override, and invalid-value tests in `tests/test_config.py`.
- Item 5: added `test_generate_story_prompt_includes_level` asserting the prompt contains `Aim for a beginner level`.
- Final checks: `uv run pytest tests/test_config.py tests/test_chains.py -q` → 27 passed; `uv run pytest -q` → 119 passed; `uv run ruff check .` → passed; `uv run ruff format --check .` → 66 files already formatted; `uv run pyright .` → 0 errors.
