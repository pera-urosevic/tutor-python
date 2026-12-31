# Add LLM timeouts and a retry budget [DONE]

## Description

`build_chat_model` passes no `timeout` or `max_retries`, so the OpenAI defaults (10-minute timeout, 2 retries) apply, and `lookup_gloss` and `check_translation` retry twice themselves on top of that. The routes are sync and run in the thread pool, so a slow endpoint can hold a worker - or an entire upload - for tens of minutes per call. Pass explicit timeout and retry values and enforce a total deadline per request.

## Files

- `backend/chains.py` (`build_chat_model`, `lookup_gloss`, `check_translation`)
- `tests/test_chains.py`

## Checklist

- [x] Pass `timeout=` and a small `max_retries=` to the `ChatOpenAI` construction (check: a test or inspection confirms both arguments)
- [x] Enforce a total deadline per lookup/translation request (check: a slow fake model is abandoned instead of retried indefinitely)
- [x] Cover the retry and deadline behavior with tests (check: `uv run pytest tests/test_chains.py` exits 0)

## Verification

- Command: `uv run pytest tests/test_chains.py && uv run ruff check . && uv run ruff format --check . && uv run pyright .`
- Expect: `exit 0`
- Manual: `none`

## Notes

- Do not add new config fields unless needed; sensible module constants are fine.
- Coordinate with task 078, which changes the retry/logging behavior of the same functions.
- Only the user may add `# type: ignore` or similar comments.
- Constants: `LLM_TIMEOUT_SECONDS = 120.0`, `LLM_MAX_RETRIES = 0` (the lookup/translation loops own retries, so SDK retries would multiply attempts), `REQUEST_DEADLINE_SECONDS = 180.0`.
- `lookup_gloss` and `check_translation` record a start time and skip the second attempt once the deadline has elapsed; each single call stays bounded by the model timeout (worst case is roughly deadline + timeout).
- Tests assert both model kwargs and that a slow failing fake model is attempted once, not retried, for both lookup and translation.
- `uv run pytest tests/test_chains.py && uv run ruff check . && uv run ruff format --check . && uv run pyright .` → exit 0 (21 passed; ruff, format and pyright clean).
