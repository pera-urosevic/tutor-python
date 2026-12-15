# Report an idle story state when nothing is generating [DONE]

## Description

With no stored story and an idle generator, `story_state` returns `"generating"` even though no thread exists. The frontend then polls until a `GET /api/story` happens to start a generation. Report an idle/empty state instead, and only report `"generating"` when a generation is actually running.

## Files

- `backend/web/api.py` (`story_state`)
- `backend/web/service.py` (`StoryGenerator`)
- `tests/web/test_api_read.py`

## Checklist

- [x] Report an idle/empty state for no story plus no running generation (check: the response no longer says `generating`)
- [x] Report `"generating"` only while the generator is running (check: a test covers both branches)
- [x] Keep the frontend polling contract working (check: frontend story-polling tests pass, or the API test documents the state)
- [x] Run the read API tests (check: `uv run pytest tests/web/test_api_read.py` exits 0)

## Verification

- Command: `uv run pytest tests/web/test_api_read.py && uv run ruff check . && uv run ruff format --check . && uv run pyright .`
- Expect: `exit 0`
- Manual: `none`

## Notes

- If the state enum changes, update the frontend handling and its tests in the same change.
- Only the user may add `# type: ignore` or similar comments.
- Added `"idle"` to `StoryState`; `story_state` returns it when there is no story and the generator is neither running nor in error.
- The frontend `StoryState` union, response guard, and `StoryBody` handle `idle` (same friendly empty message); a `StoryBody` test covers it.
- Updated `tests/web/test_api_mutations.py::test_upload_invalid_without_story_returns_upload_error_and_no_story` to expect `idle` (file outside the task's `## Files` list).
- `uv run pytest tests/web/test_api_read.py && uv run ruff check . && uv run ruff format --check . && uv run pyright .` → exit 0 (21 passed; ruff, format and pyright clean). Full suite: 175 passed. Frontend: 75 passed, `tsc --noEmit` and ESLint clean.
