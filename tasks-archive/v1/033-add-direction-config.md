# Add direction config option [DONE]

## Description

Add a `direction` setting (`ltr` or `rtl`) so target-language story text can be rendered right-to-left for languages such as Hebrew or Arabic. Apply it only to the story title and reader; leave English UI chrome and the inspector in their normal left-to-right flow. Invalid values must fail fast instead of being rendered.

## Files

- `app/config.py`
- `app/web/app.py`
- `app/web/templates/partials/story_body.html`
- `tests/test_config.py`
- `tests/web/test_story_page.py`
- `README.md`
- `PLAN.md`

## Checklist

- [x] Add `direction: str = "ltr"` to `Settings` and validate in `__post_init__` that it is exactly `ltr` or `rtl`, raising `ValueError` otherwise
- [x] Include `direction` in the story context built by `_story_context` so both `/`, `/story`, and `/story/regenerate` receive it
- [x] Render `dir="{{ direction }}"` on the story title and the reader article in `story_body.html`
- [x] Document `direction` in the README config table and the `PLAN.md` configuration key list
- [x] Add config tests for the `ltr` default, TOML and `TUTOR_DIRECTION` overrides, and rejection of an invalid value
- [x] Add a web test asserting an RTL settings instance renders `dir="rtl"` on the story text while the default renders `dir="ltr"`

## Verification

- Command: `uv run pytest tests/test_config.py tests/web/test_story_page.py -q`
- Expect: `exit 0`
- Manual: `none`

## Tests

- Files: `tests/test_config.py`, `tests/web/test_story_page.py`
- Command: `uv run pytest tests/test_config.py tests/web/test_story_page.py -q`
- Cases:
  - `load_config()` defaults `direction` to `ltr`
  - a TOML `direction = "rtl"` value is loaded
  - `TUTOR_DIRECTION` overrides the TOML value
  - an invalid value raises `ValueError` from both `load_config()` and `Settings(direction=...)`
  - the story page contains `dir="rtl"` on the title and reader when settings use RTL
  - the default story page contains `dir="ltr"`

## Notes

Direction is an explicit configuration choice; do not infer it from `target_lang`. Values are case-sensitive lowercase `ltr`/`rtl`. Do not add a `dir` attribute to `<html>` or the inspector: only the story title and reader are affected. Do not change schemas, SQLite, or audio behavior. Before completion run `uv run ruff check .`, `uv run ruff format --check .`, and `uv run pyright .`.

- Item 1: added `direction: str = "ltr"` to `Settings`, `_validate_direction()` called from `__post_init__` and from `load_config()` after merging (setattr bypasses `__post_init__`); temp-HOME script with `direction = "diagonal"` → `ok` (both constructors raise `ValueError`, defaults valid).
- Item 2: `_story_context(story, state, direction)` now includes `"direction"`; all three routes pass `resolved_settings.direction`; capture script over `/`, `/story`, `/story/regenerate` → `ok 3 renders with direction=rtl`.
- Item 3: added `dir="{{ direction }}"` to the story title and reader article; script with a seeded story → RTL page has `dir="rtl"` on both, default page has `dir="ltr"`, `<html>` and masthead unchanged.
- Item 4: added the `direction` row to the README settings table and the `direction` key plus validation note in `PLAN.md` section 5; `grep -n direction README.md PLAN.md` → 3 matches.
- Item 5: added `direction` to the defaults test plus TOML override, env override, and invalid-value tests in `tests/test_config.py`; `uv run pytest tests/test_config.py -q` → 8 passed.
- Item 6: `make_client` now takes a `direction` and returns a `TestClient`; added `test_story_text_direction_follows_settings` asserting `dir="rtl"`/`dir="ltr"` on title and reader; `uv run pytest tests/web/test_story_page.py -q` → 6 passed.
- Final checks: `uv run pytest tests/test_config.py tests/web/test_story_page.py -q` → 14 passed; `uv run pytest -q` → 115 passed; `uv run ruff check .` → passed; `uv run ruff format --check .` → 65 files already formatted; `uv run pyright .` → 0 errors.
