# Stop storing the API key in plain text [DONE]

## Description

The API key can be read from `~/.config/tutor/config.toml`, and it can also be written there. `PLAN.md` says the key must not be stored in a plain file. Keep the key in the environment only (or a secret store) and stop reading or writing it through the TOML config.

## Files

- `backend/config.py`
- `tests/test_config.py`

## Checklist

- [x] Stop loading `ai_key` from the TOML config (check: a config file containing a key does not populate `Settings.ai_key`)
- [x] Keep `AI_API_KEY` from the environment working (check: a test sets it and observes it)
- [x] Ensure no code path writes the key to the TOML file (check: grep finds no key write)

## Verification

- Command: `uv run pytest tests/test_config.py && uv run ruff check . && uv run ruff format --check . && uv run pyright .`
- Expect: `exit 0`
- Manual: `none`

## Notes

- `load_config` skips `ai_key` when merging TOML values; `AI_API_KEY` (and `TUTOR_AI_KEY`) still work through the environment.
- Added `test_ai_key_is_not_read_from_toml`; `uv run pytest tests/test_config.py && uv run ruff check . && uv run ruff format --check . && uv run pyright .` → exit 0. `grep` finds no code that writes `config.toml`.
- Coordinate with task 082 (environment read timing) and task 087 (repr).
- Only the user may add `# type: ignore` or similar comments.
