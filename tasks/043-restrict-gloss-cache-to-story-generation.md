# Restrict gloss cache to story generation [DONE]

## Description

Make the `glosses` table a story-generation-only cache. Story generation and upload already gloss every word eagerly (`gloss_story` → `lookup_missing_gloss` → `chains.lookup_gloss`), and `chains.lookup_gloss` reads and writes the cache; keep that path. Remove every other use: `/select` must only read the glosses embedded in the stored story and, on a miss, render `LOOKUP_ERROR_TEXT` without an LLM lookup or cache access. `lookup_missing_gloss` also duplicates the cache read/write that `chains.lookup_gloss` already performs, so drop the duplicate.

## Files

- `app/web/app.py`
- `app/web/service.py`
- `tests/web/test_gloss_lookup.py`
- `tests/web/test_selection.py`
- `PLAN.md`
- `README.md`

## Checklist

- [x] In `/select` (`app/web/app.py`), remove the `lookup_missing_gloss` call on a gloss miss: set `error = LOOKUP_ERROR_TEXT` when `find_gloss` returns `None`, keep the retry partial, and drop the now-unused `lookup_missing_gloss` import, `logger`, and `logging` import
- [x] In `app/web/service.py`, reduce `lookup_missing_gloss` to opening the database and delegating to `chains.lookup_gloss` (no `get_gloss`/`put_gloss`/`context_hash`), then delete the now-unused `context_hash` helper and `hashlib` import
- [x] In `tests/web/test_selection.py`, replace the lazy-lookup test with one asserting a miss renders `LOOKUP_ERROR_TEXT` and never calls `chains.lookup_gloss`
- [x] In `tests/web/test_gloss_lookup.py`, seed glosses into the story (not the cache) for the inspector tests, drop the `context_hash` import and cache helpers, and assert `lookup_missing_gloss` delegates to `chains.lookup_gloss` exactly once without reading or writing the cache
- [x] Update `PLAN.md` and `README.md` so `/select` is described as reading story glosses only and the cache as story-generation-only

## Verification

- Command: `uv run pytest tests/web/test_gloss_lookup.py tests/web/test_selection.py tests/web/test_story_upload.py -q`
- Expect: `exit 0`

## Notes

Keep the `glosses` table and its `Database.get_gloss`/`put_gloss` methods unchanged; `app/chains.py` and `app/db.py` are not part of this task. `lookup_missing_gloss` stays because `gloss_story` uses it. The upload flow is unchanged, so `tests/web/test_story_upload.py` should keep passing without edits. Do not add a new error message or UI; reuse `LOOKUP_ERROR_TEXT` and the existing retry control. Before completion run `uv run ruff check .`, `uv run ruff format --check .`, `uv run pyright .`, and the full `uv run pytest`.

- Items 1-2: `/select` now sets `error = LOOKUP_ERROR_TEXT` on a miss without calling `lookup_missing_gloss`; removed the unused `lookup_missing_gloss` import, `logger`, and `logging` import. `lookup_missing_gloss` now only opens the database and delegates to `chains.lookup_gloss`; removed `context_hash` and the `hashlib` import.
- Item 3: replaced `test_selecting_word_without_gloss_looks_up_gloss` with `test_selecting_word_without_gloss_shows_error_without_lookup`, which fails if `chains.lookup_gloss` is called and asserts the error partial with retry.
- Item 4: rewrote `tests/web/test_gloss_lookup.py` to seed glosses into the story instead of the cache; added `test_lookup_missing_gloss_delegates_without_cache_access` (fails on any `Database.get_gloss`/`put_gloss` call); removed the cache round-trip and duplicate error tests.
- Item 5: updated the cache and `/select` bullets in `PLAN.md` and the README summary line.
- Verification: `uv run pytest tests/web/test_gloss_lookup.py tests/web/test_selection.py tests/web/test_story_upload.py -q` → 34 passed; `uv run ruff check .` → passed; `uv run ruff format --check .` → 73 files already formatted; `uv run pyright .` → 0 errors; full `uv run pytest -q` → 113 passed.
