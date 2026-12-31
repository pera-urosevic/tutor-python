# Add story-mutation JSON API for regenerate, upload, and delete [DONE]

## Description

Add JSON mutation endpoints for generating a new story, uploading a story file, and deleting a story, each returning the fresh story-state JSON from task 050 so the React frontend can replace its whole page state in one response, exactly as the HTMX partial swaps do today. HTML routes stay untouched.

## Files

- `app/web/api.py`
- `app/web/app.py` (only if the shared upload helper moves)
- `tests/web/test_api_mutations.py`

## Checklist

- [x] Add `POST /api/story/regenerate` taking JSON `{topic}` (default empty), starting generation with the stripped topic or `None`, and returning the generating story-state (check: response is `state: "generating"` and the mocked generator received the topic)
- [x] Add `POST /api/story/upload` taking the multipart `story_file` field, glossing and returning the generating state for a valid `.txt` file (check: valid upload starts glossing, oversized/invalid content does not)
- [x] Return the current story-state with `upload_error` set to `UPLOAD_ERROR_TEXT` and HTTP 200 for an invalid upload — non-`.txt`, non-UTF-8, empty, or over the 10 KB limit — mirroring `_read_uploaded_text` and the HTML route (check: invalid upload returns 200, keeps the displayed story, and sets `upload_error`)
- [x] Add `POST /api/story/delete` taking JSON `{story_id}`, deleting the story and returning the newest remaining story-state or a generating state when none is left (check: deleting the displayed story returns the next newest; deleting the last story returns `generating`)
- [x] Cover the endpoints with tests in `tests/web/test_api_mutations.py` using the mocked generation from `tests/web/conftest.py` (check: `uv run pytest tests/web/test_api_mutations.py -q` exits 0)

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
- `app/web/api.py`: added `POST /api/story/regenerate` taking `{topic}` (missing/empty body and blank or null topic use the default), starting generation with the stripped topic or `None` via `StoryGenerator.start` and returning the generating story-state with the existing picker summaries; covered by `test_api_mutations.py`.
- `app/web/api.py`/`app/web/app.py`: moved `_read_uploaded_text` into `api.py` as `read_uploaded_text` (private `_read_uploaded_text` alias kept in both modules, one implementation imported back in `app.py`) and added `POST /api/story/upload` taking multipart `story_file`; a valid `.txt` upload builds the story with `build_uploaded_story`, starts glossing via `start_glossing`, and returns the generating story-state.
- `app/web/api.py`: invalid uploads (non-`.txt`, non-UTF-8, or empty/blank) return HTTP 200 with the current story-state and `upload_error` set to `UPLOAD_ERROR_TEXT`, mirroring the HTML route (`ready` when a story is displayed, otherwise the existing `story_state` logic) and start no glossing.
- `app/web/api.py`: added `POST /api/story/delete` taking `{story_id}`, deleting with no existence check and no 404 and returning the newest remaining story-state or a generating state (starting generation when none is left and the generator is not in `error`), mirroring the HTML route.
- `tests/web/test_api_mutations.py`: added 15 tests covering the mutation endpoints using the mocked generation from `tests/web/conftest.py`; `uv run pytest tests/web/test_api_mutations.py -q` → 15 passed; `uv run pytest -q && uv run ruff check . && uv run ruff format --check . && uv run pyright .` → 182 passed, all checks passed, 91 files already formatted, 0 pyright errors.
- `app/web/api.py`: upload size limited to 10 KB (`MAX_UPLOAD_SIZE_BYTES = 10 * 1024` raw bytes, read at most limit+1) in the shared `read_uploaded_text`, so oversized uploads on both the JSON and HTML routes return `upload_error` and start no glossing; exactly-at-limit uploads are accepted. Covered by boundary tests in `test_api_mutations.py` and an oversized case in `test_story_upload.py`; full verification → 185 passed.
