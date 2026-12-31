# M2: Text + gloss + LLM [DONE]

## Description

Complete and verify the M2 vertical slice: tokenization, normalization, sentence splitting, per-word gloss resolution (exact + merged), versioned gloss cache with pronunciation, and mocked story/gloss/translation LLM calls with retry/deadline behavior.

## Files

- `backend/text.py`
- `backend/chains.py`
- `backend/db.py`
- `backend/schemas.py`
- `tests/test_text.py`
- `tests/test_schemas.py`
- `tests/test_chains.py`
- `tests/web/test_gloss_lookup.py`

## Checklist

- [x] Verify token normalization, sentence splitting, and schema validation edge cases
- [x] Verify exact and merged gloss resolution, including pronunciation storage and nullability
- [x] Verify versioned gloss cache keys match `(context_hash, normalized token)`
- [x] Verify story, gloss, and translation LLM retries, deadline, and backoff with mocked models
- [x] Add/complete M2 tests and fix any failures

## Verification

- Command: `uv run pytest tests/test_text.py tests/test_schemas.py tests/test_chains.py tests/web/test_gloss_lookup.py && uv run ruff check . && uv run pyright .`
- Expect: `exit 0`
- Manual: `none`

## Notes

Keep tests fully offline with mocked LLM calls. Story generation must retry with the same 2-attempt/backoff/deadline policy as gloss and translation calls. Do not add type suppressions.

- Item 1: Added text edge tests (question/exclamation splitting, blank text, punctuation-only normalization) and schema edge tests (`SentencePayload` requires glosses, `ProfileRequest` name trim/reject blank and inherited validation, request length limits); `uv run pytest tests/test_text.py tests/test_schemas.py` → 29 passed (ruff/pyright clean).
- Item 2: Added `tests/web/test_gloss_lookup.py` tests for exact/merged resolution (stem fields, pronunciation, nullability, contiguity, empty/unknown tokens), gloss cache pronunciation/context keys, and story word gloss nullability; `uv run pytest tests/web/test_gloss_lookup.py` → 9 passed (ruff/pyright clean).
- Item 3: Added gloss cache-key version tests (exact hash formula, model/prompt/sentence sensitivity), DB lookup cache hit/miss by context+token, and service in-run cache tests keyed by `(context_hash, normalized token)`; `uv run pytest tests/web/test_gloss_lookup.py` → 13 passed (ruff/pyright clean).
- Item 4: Added `tests/test_chains.py` with stub chat model/clock covering story/gloss/translation retries, 2-attempt limit, retryable vs non-retryable status codes, 1s backoff, deadline stop, and deadline-capped backoff; `uv run pytest tests/test_chains.py` → 10 passed (ruff/pyright clean).
- Item 5: Formatted `tests/web/test_gloss_lookup.py`; `uv run pytest && uv run ruff check . && uv run ruff format --check . && uv run pyright .` → exit 0 (81 passed, 0 errors).
