# Generate and regenerate stories from the web UI [DONE]

## Description

Complete the web flow: on first visit, load the latest story or generate one in the background; add a "New story" button; poll while generation runs; persist the result and show a retry state on failure.

## Files

- `app/web/app.py`
- `app/web/service.py`
- `app/web/templates/index.html`
- `app/web/templates/partials/story_body.html`
- `app/web/static/app.js`
- `tests/web/test_story_flow.py`

## Checklist

- [x] On `GET /`, load the latest story; if none exists, start generation in the background and render a "Generating story..." partial with `hx-get`/`hx-trigger="every 2s"` polling (check: empty DB with mocked `generate_story`)
- [x] Add `POST /story/regenerate` that starts a new generation and returns the generating partial (check: the button posts to the route)
- [x] Save the generated story with `Database.save_story` and render it when ready (check: seeded generation appears in the database)
- [x] Show an error partial with a retry button when generation raises (check: mocked exception response contains the retry control)
- [x] Guard against concurrent generations with a lock or flag (check: unit test starts two requests and `generate_story` is called once)
- [x] Write tests for load, generate, fail, and regenerate paths (check: `uv run pytest tests/web/test_story_flow.py -q` exits 0)

## Verification

- Command: `uv run pytest tests/web/test_story_flow.py -q`
- Expect: `exit 0`
- Manual: start with an empty database, open the page, watch the story appear, then click "New story".

## Tests

- File: `tests/web/test_story_flow.py`
- Command: `uv run pytest tests/web/test_story_flow.py -q`
- Cases:
  - an existing story renders immediately and `generate_story` is not called
  - an empty database starts generation and returns the generating partial
  - a finished generation is persisted and rendered
  - a generation error renders the retry partial
  - two concurrent regenerate requests call `generate_story` once

## Notes

Keep LLM calls off the event loop. Mock `app.chains.generate_story` in all tests. Keep the SQLite connection per request/thread. Do not change story prompts. Before completion run `uv run ruff check .`, `uv run ruff format --check .`, and `uv run pyright .`.

- Added `StoryGenerator` in `app/web/service.py`: a lock-guarded background thread (statuses idle/running/ready/error), per-thread `Database`, saving via `Database.save_story`; `start()` is a no-op while running, so concurrent requests generate once.
- Added `GET /story` (HTMX poll) and `POST /story/regenerate` in `app/web/app.py`; `GET /` loads the latest story or starts generation. The story body moved to `partials/story_body.html` with generating/error/ready states.
- `index.html` now hosts one `#story` swap target, the "New story" button, and keeps the audio element/script outside the swap so listeners register once.
- Added `tests/web/test_story_flow.py`; autouse `chains.generate_story` mock in `tests/web/conftest.py`; updated the obsolete empty-state test in `test_story_page.py` (approved out-of-scope edit).
- `uv run pytest tests/web/test_story_flow.py -q` → 6 passed; `uv run pytest -q` → 162 passed; `uv run ruff check .`, `uv run ruff format --check .`, `uv run pyright .` → clean.
- Manual browser check (empty DB, watch story appear, click "New story") still needs user confirmation.

