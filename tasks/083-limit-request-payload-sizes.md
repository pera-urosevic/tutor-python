# Limit translation, topic and JSON body size [DONE]

## Description

`translation` and `topic` are unbounded, and uvicorn/FastAPI apply no request body limit. A large body goes straight into the LLM prompt and the cost limit. Add `Field(max_length=...)` to the request models, enforce a server-level body limit, and return 422 or 413.

## Files

- `backend/web/api.py` (`TranslationCheckRequest`, `RegenerateRequest`)
- `backend/schemas.py`
- `tests/web/test_api_mutations.py`

## Checklist

- [x] Add `Field(max_length=...)` to the `translation` and `topic` fields (check: an over-long value returns 422)
- [x] Enforce a request body size limit at the server or middleware level (check: an oversized body returns 413)
- [x] Add tests for both rejections (check: `uv run pytest tests/web/test_api_mutations.py` exits 0)

## Verification

- Command: `uv run pytest tests/web/test_api_mutations.py && uv run ruff check . && uv run ruff format --check . && uv run pyright .`
- Expect: `exit 0`
- Manual: `none`

## Notes

- Limits: `MAX_TOPIC_LENGTH = 500`, `MAX_TRANSLATION_LENGTH = 20_000`, `MAX_REQUEST_BODY_BYTES = 64 KiB` (admits a 10 KB upload plus multipart overhead); the body limit is a router-level `Content-Length` check returning 413.
- Tests: `uv run pytest tests/web/test_api_mutations.py && uv run ruff check . && uv run ruff format --check . && uv run pyright .` → exit 0.
- Pick limits that admit a full story (see the upload cap in task 084) but bound prompt cost.
- If task 084 raises the upload cap, revisit `MAX_REQUEST_BODY_BYTES`.
- Only the user may add `# type: ignore` or similar comments.
