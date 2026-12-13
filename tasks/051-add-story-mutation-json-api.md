# Add story-mutation JSON API for regenerate, upload, and delete

## Description

Add JSON mutation endpoints for generating a new story, uploading a story file, and deleting a story, each returning the fresh story-state JSON from task 050 so the React frontend can replace its whole page state in one response, exactly as the HTMX partial swaps do today. HTML routes stay untouched.

## Files

- `app/web/api.py`
- `app/web/app.py` (only if the shared upload helper moves)
- `tests/web/test_api_mutations.py`

## Checklist

- [ ] Add `POST /api/story/regenerate` taking JSON `{topic}` (default empty), starting generation with the stripped topic or `None`, and returning the generating story-state (check: response is `state: "generating"` and the mocked generator received the topic)
- [ ] Add `POST /api/story/upload` taking the multipart `story_file` field, glossing and returning the generating state for a valid `.txt` file (check: valid upload starts glossing, oversized/invalid content does not)
- [ ] Return the current story-state with `upload_error` set to `UPLOAD_ERROR_TEXT` and HTTP 200 for an invalid upload — non-`.txt`, non-UTF-8, or empty — mirroring `_read_uploaded_text` and the HTML route (check: invalid upload returns 200, keeps the displayed story, and sets `upload_error`)
- [ ] Add `POST /api/story/delete` taking JSON `{story_id}`, deleting the story and returning the newest remaining story-state or a generating state when none is left (check: deleting the displayed story returns the next newest; deleting the last story returns `generating`)
- [ ] Cover the endpoints with tests in `tests/web/test_api_mutations.py` using the mocked generation from `tests/web/conftest.py` (check: `uv run pytest tests/web/test_api_mutations.py -q` exits 0)

## Verification

- Command: `uv run pytest -q && uv run ruff check . && uv run ruff format --check . && uv run pyright .`
- Expect: `exit 0`
- Manual: `none`

## Notes

- Every mutation returns the same story-state shape defined in task 050, including `stories`, `selected_story_id`, and `upload_error`; there is no separate story-picker endpoint, because the picker state is part of the story-state, replacing the HTMX out-of-band picker swap.
- Keep routes sync `def`. Reuse `StoryGenerator.start`/`start_glossing`, `build_uploaded_story`, and the `_read_uploaded_text` validation rules from `app/web/app.py` (move the helper into `api.py` if needed and import it back; keep one implementation). Do not change `service.py`, `db.py`, `schemas.py`, or `chains.py`.
- Delete mirrors the HTML route: no existence check and no 404 — deleting an unknown id still returns the current latest/generating state.
- Python-multipart stays a dependency; the upload endpoint needs it just as the HTML upload does.
- Keep tab indentation and double quotes. No frontend, template, `app.js`, or CSS changes in this task.
- Depends on task 050; consumed by tasks 054-055.
