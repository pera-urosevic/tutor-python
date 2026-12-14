# Rename base_url to ai_url and add ai_key [DONE]

## Description

Rename the `Settings.base_url` field to `ai_url` and add a new `ai_key` field
(defaulting to the `AI_API_KEY` environment variable). `build_chat_model` in
`backend/chains.py` must pass `base_url=settings.ai_url` and
`api_key=settings.ai_key` to `init_chat_model`, moving authentication out of
implicit env reads into config. Update the tests and the docs that describe
the old key.

## Files

- `backend/config.py`
- `backend/chains.py`
- `tests/test_chains.py`
- `tests/test_config.py`
- `README.md`
- `PLAN.md`

## Checklist

- [x] Rename the `Settings` field `base_url` to `ai_url` in `backend/config.py`, still defaulting to `os.environ.get("AI_API_URL", "")`
- [x] Add the `Settings` field `ai_key` defaulting to `os.environ.get("AI_API_KEY", "")`
- [x] Pass `base_url=settings.ai_url` and `api_key=settings.ai_key` in `build_chat_model` in `backend/chains.py`
- [x] Rename `test_build_chat_model_passes_model_and_base_url` in `tests/test_chains.py` to cover the renamed field and assert `api_key` is passed; add a `tests/test_config.py` test covering the `ai_key` default
- [x] Update the settings table in `README.md` (replace the `base_url` row with `ai_url`, add an `ai_key` row, fix the note saying secrets are not a `Settings` field) and the keys line in `PLAN.md`

## Verification

- Command: `uv run ruff check . && uv run ruff format --check . && uv run pyright . && uv run pytest`
- Expect: `exit 0`
- Manual: `none`

## Notes

- Env-var overrides derive from the field name, so the rename changes
  `TUTOR_BASE_URL` to `TUTOR_AI_URL`; the new field gets `TUTOR_AI_KEY`.
  Do not add migration for existing `~/.config/tutor/config.toml` files that
  still contain `base_url`; the old key is simply ignored.
- Do not log, print, or expose `ai_key` anywhere (it is not sent to the
  frontend; `backend/web/api.py` does not serialize `Settings`).
- Keep the app local-first: with `AI_API_KEY` unset, `build_chat_model` must
  still construct without error.
- Do not change other `Settings` fields, chain prompts, or validation logic.
- Keep formatting per Ruff config (tabs, double quotes).
- Items 1-4 applied together (code+tests are one atomic change under the suite-wide verification): `backend/config.py` renamed `base_url` → `ai_url` and added `ai_key` (default `os.environ.get("AI_API_KEY", "")`); `backend/chains.py` `build_chat_model` now passes `base_url=settings.ai_url` and `api_key=settings.ai_key`; `tests/test_chains.py` test renamed to `test_build_chat_model_passes_model_base_url_and_api_key` asserting the new kwargs; `tests/test_config.py` gained `test_ai_key_default_from_environment`. Verified with `uv run ruff check . && uv run ruff format --check . && uv run pyright . && uv run pytest` → exit 0 (143 passed; one rerun after Ruff reformatted the long test signature).
- Item 5 applied: `README.md` note and settings table now document `ai_url`/`ai_key` (table column widths kept at 15/22/45/177); `PLAN.md` line 41 call signature, keys list, defaults line, and secrets line updated to match (secrets line rewritten since `ai_key` is now config-settable). Verified with the same suite command → exit 0 (143 passed).