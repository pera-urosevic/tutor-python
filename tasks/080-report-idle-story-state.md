# Report an idle story state when nothing is generating

## Description

With no stored story and an idle generator, `story_state` returns `"generating"` even though no thread exists. The frontend then polls until a `GET /api/story` happens to start a generation. Report an idle/empty state instead, and only report `"generating"` when a generation is actually running.

## Files

- `backend/web/api.py` (`story_state`)
- `backend/web/service.py` (`StoryGenerator`)
- `tests/web/test_api_read.py`

## Checklist

- [ ] Report an idle/empty state for no story plus no running generation (check: the response no longer says `generating`)
- [ ] Report `"generating"` only while the generator is running (check: a test covers both branches)
- [ ] Keep the frontend polling contract working (check: frontend story-polling tests pass, or the API test documents the state)
- [ ] Run the read API tests (check: `uv run pytest tests/web/test_api_read.py` exits 0)

## Verification

- Command: `uv run pytest tests/web/test_api_read.py && uv run ruff check . && uv run ruff format --check . && uv run pyright .`
- Expect: `exit 0`
- Manual: `none`

## Notes

- If the state enum changes, update the frontend handling and its tests in the same change.
- Only the user may add `# type: ignore` or similar comments.
