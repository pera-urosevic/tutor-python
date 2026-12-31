# M4: JSON API [DONE]

## Description

Complete and verify the M4 vertical slice: all `/api` routes, safety guards, active-pair story lookups, delete by id, words-round rules, profile endpoints, and consistent HTTP error `detail` responses with API tests.

## Files

- `backend/web/api.py`
- `backend/web/app.py`
- `backend/schemas.py`
- `tests/web/test_app.py`
- `tests/web/test_api_read.py`
- `tests/web/test_api_mutations.py`
- `tests/web/test_profiles_api.py`
- `tests/web/test_profiles_flow.py`
- `tests/web/test_selection.py`
- `tests/web/test_words_round.py`
- `tests/web/test_audio.py`
- `tests/web/test_react_shell.py`

## Checklist

- [x] Verify Host allowlist, Origin guard for non-safe methods, declared-body-size 413 guard, and audio `Cache-Control: public, max-age=31536000, immutable`
- [x] Verify story read/select/translation lookups only resolve in the active language pair and return 404 otherwise; regenerate busy returns 409
- [x] Verify delete resolves by id regardless of pair, never auto-generates, and missing AI config returns 400
- [x] Verify words rounds require a glossed goal word and five distinct distractors excluding the normalized answer; translation empty text returns 422 and LLM failure 502
- [x] Verify profile endpoints never return `ai_key`, expose `has_key`, preserve existing keys on empty/omitted `ai_key`, and return 409 for duplicate names
- [x] Add/complete M4 tests and fix any failures

## Verification

- Command: `uv run pytest tests/web && uv run ruff check . && uv run pyright .`
- Expect: `exit 0`
- Manual: `none`

## Notes

Success payloads contain no UI copy; errors use HTTP status plus `detail`. Follow the locked blueprint response shapes exactly, including no `idle_text`, `error`, or `upload_error`. Mock LLM/audio; no network calls.

- Item 1: Added `tests/web/test_app.py` (loopback Host allowlist rejection, Origin guard for unsafe methods/allowed origins/safe GET, declared content-length 413) and `tests/web/test_audio.py` (stored bytes, `audio/ogg`, immutable `Cache-Control`, 404 without synthesis); `uv run pytest tests/web/test_app.py tests/web/test_audio.py` → 5 passed (ruff/pyright clean).
- Item 2: Added `tests/web/test_api_read.py` covering active-pair story read/list/selected IDs, foreign/missing 404s, translation lookup pair scoping/empty 422/success/failure 502, and regenerate busy 409; added `tests/web/test_selection.py` for gloss/lookup/audio responses, null gloss/audio, active-pair scoping, and index 404s; both files pass pytest/ruff/pyright.
- Item 3: Added `tests/web/test_api_mutations.py` verifying delete by id across pairs with audio/cascade cleanup, no auto-generation/LLM calls, idle reload, and missing-AI 400 on regenerate/upload/translation while delete still succeeds; `uv run pytest tests/web/test_api_mutations.py` → 2 passed (ruff/pyright clean).
- Item 4: Added `tests/web/test_words_round.py` covering 404 no active playable glossed sentence, 409 insufficient distinct distractors excluding normalized answer, and 200 six distinct options with goal gloss/lookup link; translation 422/502 covered in `test_api_read.py`; `uv run pytest tests/web/test_words_round.py` → 3 passed (ruff/pyright clean).
- Item 5: Added `tests/web/test_profiles_api.py` (no `ai_key` in responses, `has_key`, omitted/empty key preservation and replacement at rest, 409 duplicate names, 422 validation, 404 mutations) and `tests/web/test_profiles_flow.py` (active-profile update/activate/delete refresh without restart, Default seed/restore); `uv run pytest tests/web/test_profiles_api.py tests/web/test_profiles_flow.py` → 6 passed (ruff/pyright clean).
- Item 6: Added `tests/web/test_react_shell.py`; formatted `tests/web/test_selection.py`; `uv run pytest tests/web && uv run ruff check . && uv run pyright .` → exit 0 (58 web tests; 132 total passed, ruff format clean, pyright 0 errors).
