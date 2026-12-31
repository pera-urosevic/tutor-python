# Return conflict when a generation is already running [DONE]

## Description

`StoryGenerator.start` and `start_glossing` return early when the status is `"running"`, but the routes still answer `state="generating"`. The new topic or the uploaded story is silently dropped and the client gets no message. Return `409 Conflict` (or an explicit error field), or queue the request, so the client knows what happened.

## Files

- `backend/web/service.py` (`StoryGenerator.start`, `start_glossing`)
- `backend/web/api.py` (`/api/story/regenerate`, `/api/story/upload`)
- `tests/web/test_api_mutations.py`

## Checklist

- [x] Make the generator report whether a start was accepted or rejected (check: the return value distinguishes both cases)
- [x] Return 409 (or an error field) from regenerate and upload while a generation is running (check: a test posts during a running generation and asserts the conflict)
- [x] Confirm the dropped topic/story is not silently lost (check: the test asserts a client-visible error)
- [x] Run the mutation API tests (check: `uv run pytest tests/web/test_api_mutations.py` exits 0)

## Verification

- Command: `uv run pytest tests/web/test_api_mutations.py && uv run ruff check . && uv run ruff format --check . && uv run pyright .`
- Expect: `exit 0`
- Manual: `none`

## Notes

- If the frontend expects the old `generating` response, update its error handling and tests too.
- Only the user may add `# type: ignore` or similar comments.
- `StoryGenerator.start` and `start_glossing` now return `bool`; `/api/story/regenerate` and `/api/story/upload` answer `409` with `GENERATION_RUNNING_TEXT` when the start is rejected.
- Updated `tests/web/test_story_flow.py::test_concurrent_regeneration_calls_generate_once` to assert the second call gets `409`; the frontend already keeps the current state on a failed mutation, so no frontend change was needed.
- `uv run pytest tests/web/test_api_mutations.py && uv run ruff check . && uv run ruff format --check . && uv run pyright .` → exit 0 (20 passed; ruff, format and pyright clean). Full suite: 174 passed.
