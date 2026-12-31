# Add read-only JSON API for story, selection, and translation check [DONE]

## Description

Add the JSON endpoints a React frontend will consume to read the current story page, look up a selected word, and check a translation, mirroring the data the HTMX routes already produce. The HTML/HTMX routes stay untouched and remain the live UI until task 057.

## Files

- `app/web/api.py`
- `app/web/app.py`
- `tests/web/test_api_read.py`

## Checklist

- [x] Add `app/web/api.py` with request/response models and a story-state builder, moving the shared DB/state helpers (`_latest_story`, `_story_summaries`, `_sentences`, `_story_state`, `_selected_story_id`) out of `app/web/app.py` and importing them back so HTML routes behave identically (check: existing `tests/web` suite still passes unchanged)
- [x] Add `GET /api/story` (optional `story_id` query) returning the story-state JSON (check: seeded DB returns a ready story with tokenized sentences; unknown `story_id` returns 404)
- [x] Add `POST /api/select` taking JSON `{sentence, token, story_id}` and returning the gloss or lookup error with `word_text`, `sentence_text`, `lookup_link`, `sentence_lookup_link`, and `direction` (check: gloss hit returns the gloss, miss returns the error text, out-of-range indices and missing story return 404)
- [x] Add `POST /api/translation/check` taking JSON `{translation, story_id}` and returning `{feedback, error}` with the existing empty/error texts (check: empty translation and mocked LLM failure return errors, success returns verdict and corrections, missing story returns 404)
- [x] Cover the endpoints with tests in `tests/web/test_api_read.py` reusing the autouse generation mock from `tests/web/conftest.py` (check: `uv run pytest tests/web/test_api_read.py -q` exits 0)

## Verification

- Command: `uv run pytest -q && uv run ruff check . && uv run ruff format --check . && uv run pyright .`
- Expect: `exit 0`
- Manual: `none`

## Notes

Story-state JSON shape (reused by every later task): `{state, direction, target_lang, native_lang, selected_story_id, stories: [{id, title, created_at}], story: {id, title, target_lang, native_lang, sentences: [{index, text, tokens}]} | null, upload_error}`. `state` is `ready`, `generating`, or `error`, computed by the existing `_story_state` logic; `tokens` come from `tokenize()` exactly as `_sentences` does today. Top-level `target_lang`/`native_lang` are the settings languages (the story object carries its own when present). `upload_error` is always present and `null` until task 051 sets it.

- `GET /api/story` must reproduce the `GET /` side effect: when there is no story and the generator is not in `error`, call `generator.start()` and report `generating`.
- Keep routes as sync `def` so FastAPI runs LLM/DB work in the threadpool, as the HTML routes do. Reuse `app/web/service.py` helpers and text constants (`find_gloss`, `check_story_translation`, `LOOKUP_ERROR_TEXT`, `TRANSLATION_EMPTY_TEXT`, `TRANSLATION_ERROR_TEXT`, `IDLE_TEXT`); do not change `service.py`, `db.py`, `schemas.py`, or `chains.py`.
- Mount the router in `create_app` via a factory such as `create_api_router(settings, generator)` defined in `api.py`; `app.py` keeps the HTML routes and only registers the router.
- Keep tab indentation and double quotes. No frontend, template, `app.js`, or CSS changes in this task.
- First task in the HTMX-to-React series (050-057); 051 extends this API, 052-056 consume it.
- `app/web/api.py`/`app/web/app.py`: moved the shared DB/state helpers into `api.py` as public `latest_story`/`story_summaries`/`selected_story_id`/`story_sentences`/`story_state` (private `_…` aliases kept in both modules; public names avoid pyright strict private-usage errors), imported them back in `app.py`, and mounted `create_api_router(settings, generator)`; `uv run pytest tests/web -q` → 80 passed.
- `app/web/api.py`: added `GET /api/story` returning the story-state shape from the notes (404 for unknown `story_id`, `generator.start()` + `generating` when there is no story and the generator is not in `error`); covered by `test_api_read.py`.
- `app/web/api.py`: added `POST /api/select` returning `gloss`/`error` with `word_text`, `sentence_text`, `lookup_link`, `sentence_lookup_link`, and `direction` (404 for missing story or out-of-range indices); covered by `test_api_read.py`.
- `app/web/api.py`: added `POST /api/translation/check` returning `{feedback, error}` with the existing empty/error texts (404 for missing story); covered by `test_api_read.py`.
- `tests/web/test_api_read.py`: added 20 tests covering the read endpoints; `uv run pytest -q && uv run ruff check . && uv run ruff format --check . && uv run pyright .` → 167 passed, all checks passed, 91 files already formatted, 0 pyright errors.
