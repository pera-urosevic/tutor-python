# Bound LLM calls during story glossing [DONE]

## Description

`gloss_story` calls `lookup_missing_gloss` for every unknown token. Each call opens a new `Database`, and each cache miss builds a new chat model and invokes the LLM with two attempts. Uploads are accepted up to 10 KB (roughly 1500 words), so one cold-cache upload can start ~1500 sequential calls and keep the background thread busy for hours, even after the page is closed. Reuse one connection and one model for the loop, batch and cache lookups, and cap the number of new words per story.

## Files

- `backend/web/service.py` (`gloss_story`, `lookup_missing_gloss`)
- `backend/web/api.py` (upload limit)
- `tests/web/test_gloss_lookup.py`
- `tests/web/test_story_upload.py`

## Checklist

- [x] Build the database connection and chat model once per glossing run (check: no per-token construction remains)
- [x] Batch or cache lookups so repeated words across a request do not call the LLM again (check: a test with repeated unknown tokens observes one lookup)
- [x] Enforce a maximum number of new words per story and return a clear error above it (check: an over-cap upload is rejected with a client error)
- [x] Run the gloss and upload tests (check: `uv run pytest tests/web/test_gloss_lookup.py tests/web/test_story_upload.py` exits 0)

## Verification

- Command: `uv run pytest tests/web/test_gloss_lookup.py tests/web/test_story_upload.py && uv run ruff check . && uv run ruff format --check . && uv run pyright .`
- Expect: `exit 0`
- Manual: `none`

## Notes

- The cap must interact sensibly with the upload cap from task 084; document the chosen limit.
- Do not add a rate-limit dependency if a simple cap covers the requirement.
- Only the user may add `# type: ignore` or similar comments.
- `build_chat_model` is memoized per configuration with `functools.cache` (user approved touching `backend/chains.py`), `lookup_missing_gloss` now takes the shared `Database`, and `gloss_story` caches successful glosses per normalized surface for the run.
- Chosen cap: `MAX_NEW_WORDS = 100` distinct unglossed normalized tokens; uploads above it are rejected with HTTP 413 (`count_new_words`). With WAL and a warm process the cap bounds a cold-cache upload to roughly a few minutes of sequential LLM calls, and it stays the limiting factor if task 084 raises the 10 KB transport cap.
- Tests: repeated `Hola` across sentences now triggers one lookup; an upload with 101 distinct words returns 413 without starting glossing; equal settings reuse one chat model instance.
- `uv run pytest tests/web/test_gloss_lookup.py tests/web/test_story_upload.py && uv run ruff check . && uv run ruff format --check . && uv run pyright .` → exit 0 (10 passed; ruff, format and pyright clean).
