# Return conflict when a generation is already running

## Description

`StoryGenerator.start` and `start_glossing` return early when the status is `"running"`, but the routes still answer `state="generating"`. The new topic or the uploaded story is silently dropped and the client gets no message. Return `409 Conflict` (or an explicit error field), or queue the request, so the client knows what happened.

## Files

- `backend/web/service.py` (`StoryGenerator.start`, `start_glossing`)
- `backend/web/api.py` (`/api/story/regenerate`, `/api/story/upload`)
- `tests/web/test_api_mutations.py`

## Checklist

- [ ] Make the generator report whether a start was accepted or rejected (check: the return value distinguishes both cases)
- [ ] Return 409 (or an error field) from regenerate and upload while a generation is running (check: a test posts during a running generation and asserts the conflict)
- [ ] Confirm the dropped topic/story is not silently lost (check: the test asserts a client-visible error)
- [ ] Run the mutation API tests (check: `uv run pytest tests/web/test_api_mutations.py` exits 0)

## Verification

- Command: `uv run pytest tests/web/test_api_mutations.py && uv run ruff check . && uv run ruff format --check . && uv run pyright .`
- Expect: `exit 0`
- Manual: `none`

## Notes

- If the frontend expects the old `generating` response, update its error handling and tests too.
- Only the user may add `# type: ignore` or similar comments.
