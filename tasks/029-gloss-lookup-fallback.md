# Look up missing glosses on demand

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

- [ ] Add a service function that opens a per-request `Database`, returns a cached gloss when present, otherwise calls `lookup_gloss(settings, db, sentence_text, token)` and persists the result (check: mocked chain test)
- [ ] Make `/select` run the lookup for missing glosses and return the gloss partial with surface, translation, lemma, pos, and pronunciation placeholder (check: response contains each field)
- [ ] Show an HTMX loading indicator while the request runs (check: `hx-indicator` is present in the template)
- [ ] Return an error partial with a retry button when the lookup fails (check: mocked exception returns the error and retry markup)
- [ ] Ensure the endpoint runs blocking DB/LLM work in a threadpool so other requests are not blocked (check: endpoint is a `def` or uses `run_in_threadpool`)
- [ ] Write tests for cached, generated, and failed lookups (check: `uv run pytest tests/web/test_gloss_lookup.py -q` exits 0)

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
