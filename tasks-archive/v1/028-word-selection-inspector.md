# Select words and show the inspector [DONE]

## Description

Make the story reader interactive: clicking a word or using the keyboard selects it, highlights it, and updates an inspector sidebar with the gloss already present in the story payload (or an idle message). Use HTMX for the click request and a small vanilla JS file for keyboard shortcuts.

## Files

- `app/web/app.py`
- `app/web/service.py`
- `app/web/templates/index.html`
- `app/web/templates/partials/inspector.html`
- `app/web/static/app.js`
- `app/web/static/style.css`
- `tests/web/test_selection.py`

## Checklist

- [x] Add a `find_gloss(sentence, token)` helper in `app/web/service.py` using `normalize` and `WordGloss.normalized_surface` (check: unit test covers punctuation and case)
- [x] Add `POST /select` accepting form fields `sentence` and `token`, returning the inspector partial plus an out-of-band highlighted word (check: `TestClient.post` returns 200 and the gloss text)
- [x] Render word spans with `hx-post="/select"`, `hx-target="#inspector"`, and the sentence/token values (check: HTML contains the HTMX attributes)
- [x] Add `app.js` keyboard handling for `ArrowLeft`/`p`, `ArrowRight`/`n`, and `Escape` that moves the selection and posts the same request (check: served script contains the bindings)
- [x] Show idle text when the word has no gloss (check: response contains the idle message)
- [x] Reject out-of-range indices with 404 and test it (check: `uv run pytest tests/web/test_selection.py -q` exits 0)

## Verification

- Command: `uv run pytest tests/web/test_selection.py -q`
- Expect: `exit 0`
- Manual: open the page, click a word, and confirm the highlight and inspector update.

## Tests

- File: `tests/web/test_selection.py`
- Command: `uv run pytest tests/web/test_selection.py -q`
- Cases:
  - `find_gloss` matches case- and punctuation-insensitive surfaces
  - selecting a word with a gloss returns the gloss fields
  - selecting a word without a gloss returns the idle text
  - out-of-range sentence or token indices return 404
  - the rendered page includes the HTMX attributes and `app.js`

## Notes

Keep selection state in the DOM/request only; no server-side cursor yet. Do not call the LLM in this task. Do not modify `app/main.py`. Before completion run `uv run ruff check .`, `uv run ruff format --check .`, and `uv run pyright .`.

- `app/web/service.py`: new `find_gloss(sentence, token)` using `normalize` and `WordGloss.normalized_surface`, plus shared `IDLE_TEXT`.
- `app/web/app.py`: shared `_latest_story` helper; `POST /select` reads form fields `sentence`/`token`, returns the inspector partial with an out-of-band highlighted word, and raises 404 for a missing story or out-of-range indices.
- `app/web/templates/index.html` + `app/web/templates/partials/inspector.html`: word spans carry `hx-post="/select"`, `hx-target="#inspector"`, `hx-swap="outerHTML"`, and `hx-vals` for the indices; added the inspector panel, OOB word swap, and the `app.js` script tag.
- `app/web/static/app.js`: click handling clears the previous highlight; `ArrowLeft`/`p`, `ArrowRight`/`n` move the selection and post to `/select`; `Escape` clears the selection and restores the idle text.
- `app/web/static/style.css`: reader/inspector layout, selected-word highlight, and inspector/gloss styles.
- `pyproject.toml` + `uv.lock`: added `python-multipart`, required by FastAPI `Form(...)` (approved by the user).
- `tests/web/test_selection.py`: 10 cases for case/punctuation-insensitive `find_gloss`, gloss and idle responses, OOB highlight, out-of-range/missing-story 404s, rendered HTMX attributes, and served keyboard bindings.
- `uv run pytest tests/web/test_selection.py -q` → 10 passed; `uv run ruff check .` → ok; `uv run ruff format --check .` → ok; `uv run pyright .` → 0 errors; `uv run pytest -q` → 141 passed.
- Manual browser check (click a word and confirm highlight/inspector) was not run in this environment; covered by endpoint and markup tests.
