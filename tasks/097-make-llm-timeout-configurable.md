# Make the LLM timeout configurable [DONE]

## Description

The chat model timeout was a hard-coded `LLM_TIMEOUT_SECONDS = 120.0`, so a slow endpoint could not be tuned without a code change, and requests that legitimately need more than two minutes failed with `OpenAITimeoutError`. Move it into `Settings` as `llm_timeout` (default 300 s) so it can be set in `config.toml` or with `TUTOR_LLM_TIMEOUT`, pass it to the chat model, key the model cache by it, and derive the retry deadline from it (2x the timeout).

## Files

- `backend/config.py` (`Settings`, `load_config`)
- `backend/chains.py` (`build_chat_model`, `lookup_gloss`, `check_translation`)
- `tests/test_config.py`
- `tests/test_chains.py`
- `README.md`
- `PLAN.md`

## Checklist

- [x] Add `llm_timeout: float = 300.0` to `Settings` and validate that it is positive
- [x] Read `llm_timeout` from TOML and `TUTOR_LLM_TIMEOUT`, rejecting non-numeric or non-positive values
- [x] Pass `timeout=settings.llm_timeout` to `init_chat_model` and include it in the `_chat_model` cache key
- [x] Replace `REQUEST_DEADLINE_SECONDS` with `REQUEST_DEADLINE_FACTOR` (2x the timeout)
- [x] Cover the default, TOML and env overrides, invalid values, timeout pass-through, cache separation, and deadline behavior with tests
- [x] Document `llm_timeout` in the README settings table and `PLAN.md`

## Verification

- Command: `uv run pytest -q && uv run ruff check . && uv run ruff format --check . && uv run pyright .`
- Expect: `exit 0`
- Manual: `none`

## Notes

- Follow-up to task 077, which introduced the hard-coded timeout and retry budget.
- `llm_timeout` accepts TOML numbers (or numeric strings) and `TUTOR_LLM_TIMEOUT`; other TOML value types are ignored like the other settings.
- The retry deadline is now twice the timeout, so the default budget is 600 s; each single call stays bounded by `llm_timeout`.
- Changing the timeout rebuilds the cached chat model instead of reusing the old one.
- Only the user may add `# type: ignore` or similar comments.
- Applied 2026-12-16: full suite 214 passed; `ruff check`, `ruff format --check`, and `pyright` clean.
