# Log LLM errors and validate AI config at startup [DONE]

## Description

`check_translation` and `lookup_gloss` catch a bare `Exception`, retry the identical call twice with no backoff, and return `None` without logging. A missing `AI_API_KEY` / `AI_API_URL` surfaces only as a generic "Could not check this translation." There is no config validation at startup, and `build_chat_model` sits outside the try/except, so credential errors propagate up to `_generate` and kill story generation. Log failures with `logger.exception`, add backoff, and validate the AI config at startup so the app fails fast with a clear message.

## Files

- `backend/chains.py`
- `backend/config.py`
- `backend/web/app.py`
- `tests/test_chains.py`
- `tests/test_config.py`

## Checklist

- [x] Log swallowed LLM errors with `logger.exception` and add backoff between retries (check: a test captures the log record)
- [x] Validate the AI URL and key at startup and exit with a clear message when missing (check: starting without `AI_API_KEY` fails fast)
- [x] Keep credential errors from escaping story generation unhandled (check: `build_chat_model` is covered by the error handling)
- [x] Run the chain and config tests (check: `uv run pytest tests/test_chains.py tests/test_config.py` exits 0)

## Verification

- Command: `uv run pytest tests/test_chains.py tests/test_config.py && uv run ruff check . && uv run ruff format --check . && uv run pyright .`
- Expect: `exit 0`
- Manual: `none`

## Notes

- Make the startup validation testable so the test suite can run without real credentials.
- Coordinate with task 077 (timeout/retry budget) and task 082 (environment read timing).
- Only the user may add `# type: ignore` or similar comments.
- `lookup_gloss`, `check_translation`, and `generate_story` log failures with `logger.exception`; retries sleep `RETRY_BACKOFF_SECONDS` (bounded by the remaining deadline) and skip non-retryable HTTP statuses such as 404.
- `validate_ai_settings` in `backend/config.py` checks `ai_url` and `ai_key`; `main` catches it and exits with "Tutor cannot start: ..." before Uvicorn runs.
- `build_chat_model` is now inside the `try` blocks of both retry loops and `generate_story`, so credential errors are logged and handled instead of escaping unlogged.
- `uv run pytest tests/test_chains.py tests/test_config.py && uv run ruff check . && uv run ruff format --check . && uv run pyright .` → exit 0 (50 passed; ruff, format and pyright clean). Full suite: 171 passed.
