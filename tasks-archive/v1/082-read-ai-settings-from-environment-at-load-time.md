# Read AI settings from the environment at load time [DONE]

## Description

`Settings` reads `AI_API_URL` and `AI_API_KEY` in the class body, so the values are captured once at import. Setting `AI_API_KEY` after importing `backend.config` leaves both `Settings().ai_key` and `load_config().ai_key` at the old value. Read the environment inside `load_config()` or `Settings.__post_init__` instead.

## Files

- `backend/config.py` (`Settings`, `load_config`)
- `tests/test_config.py`

## Checklist

- [x] Move the environment reads out of the class body (check: no `os.environ.get` remains at class-definition scope)
- [x] Add a test that sets `AI_API_KEY` after import and observes the new value (check: both `Settings()` and `load_config()` reflect it)
- [x] Keep TOML precedence behavior intact (check: existing config tests pass)

## Verification

- Command: `uv run pytest tests/test_config.py && uv run ruff check . && uv run ruff format --check . && uv run pyright .`
- Expect: `exit 0`
- Manual: `none`

## Notes

- `ai_url`/`ai_key` now use `field(default_factory=...)` via `_env_default`, so the environment is read at instantiation (explicit constructor values still win); TOML and `TUTOR_*` precedence unchanged.
- Added `test_ai_key_is_read_from_environment_at_instantiation`; `uv run pytest tests/test_config.py && uv run ruff check . && uv run ruff format --check . && uv run pyright .` → exit 0.
- Coordinate with task 086, which stops reading the key from the TOML file.
- Only the user may add `# type: ignore` or similar comments.
