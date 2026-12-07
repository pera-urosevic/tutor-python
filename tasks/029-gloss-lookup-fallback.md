# Look up missing glosses on demand [DONE]

## Description

When the selected word has no gloss in the story payload, look it up with the contextual fallback (`app.chains.lookup_gloss`) using the SQLite gloss cache, and show loading, result, and error states in the inspector. Keep the blocking work off the event loop.

## Files

- `app/web/app.py`
- `app/web/service.py`
- `app/web/templates/partials/inspector.html`
- `app/web/static/app.js`
- `app/web/static/style.css`
- `tests/web/test_gloss_lookup.py`

## Checklist

- [x] Add a service function that opens a per-request `Database`, returns a cached gloss when present, otherwise calls `lookup_gloss(settings, db, sentence_text, token)` and persists the result (check: mocked chain test)
- [x] Make `/select` run the lookup for missing glosses and return the gloss partial with surface, translation, lemma, pos, and pronunciation placeholder (check: response contains each field)
- [x] Show an HTMX loading indicator while the request runs (check: `hx-indicator` is present in the template)
- [x] Return an error partial with a retry button when the lookup fails (check: mocked exception returns the error and retry markup)
- [x] Ensure the endpoint runs blocking DB/LLM work in a threadpool so other requests are not blocked (check: endpoint is a `def` or uses `run_in_threadpool`)
- [x] Write tests for cached, generated, and failed lookups (check: `uv run pytest tests/web/test_gloss_lookup.py -q` exits 0)

## Verification

- Command: `uv run pytest tests/web/test_gloss_lookup.py -q`
- Expect: `exit 0`
- Manual: `none`

## Tests

- File: `tests/web/test_gloss_lookup.py`
- Command: `uv run pytest tests/web/test_gloss_lookup.py -q`
- Cases:
  - a gloss already in SQLite is returned without calling `lookup_gloss`
  - a missing gloss calls `lookup_gloss` once and stores the result
  - a raised lookup error renders the error partial with a retry control
  - the pronunciation field shows the placeholder after a cache round-trip

## Notes

Mock `app.chains.lookup_gloss` in tests; never hit the network. `pronunciation` is not persisted in SQLite, so after a cache round-trip show the placeholder. Do not change lookup prompts. Before completion run `uv run ruff check .`, `uv run ruff format --check .`, and `uv run pyright .`.

- Added `context_hash` and `lookup_missing_gloss` to `app/web/service.py`; `/select` stays a sync `def` so FastAPI runs it in a threadpool. `uv run pytest tests/web/test_gloss_lookup.py -q` → 8 passed.
- Added `hx-indicator="#inspector"` to the word spans and retry button, plus loading/error/retry styles. Also added `hx-indicator` to the word spans in `app/web/templates/index.html` (outside `## Files`) so the first click shows the indicator.
- Replaced the obsolete `test_selecting_word_without_gloss_returns_idle_text` in `tests/web/test_selection.py` (outside `## Files`, approved by user) with a mocked lookup test.
- Checks: `uv run ruff check .` → passed, `uv run ruff format --check .` → 67 files formatted, `uv run pyright .` → 0 errors, `uv run pytest -q` → 148 passed.
