# Version the gloss cache key [DONE]

## Description

The gloss cache is keyed only on `(target_lang, native_lang, token, sha256(sentence))`. After changing `chat_model` or a prompt, stale glosses are still served. Include a model/prompt version in the key, or invalidate the cache when either changes.

## Files

- `backend/chains.py` (`lookup_gloss`)
- `backend/db.py` (gloss cache read/write and schema version)
- `tests/test_chains.py`
- `tests/test_db.py`

## Checklist

- [x] Add a model/prompt version to the cache key (check: changing the version misses the cache)
- [x] Handle existing cached rows safely via a migration or a versioned key (check: migration tests pass)
- [x] Add a test that a different model or version does not serve a stale gloss (check: the test passes)

## Verification

- Command: `uv run pytest tests/test_chains.py tests/test_db.py && uv run ruff check . && uv run ruff format --check . && uv run pyright .`
- Expect: `exit 0`
- Manual: `none`

## Notes

- `chains.gloss_cache_key` hashes `"{chat_model}:{sha256(gloss prompt)[:16]}\n{sentence}"`; the gloss prompt text lives in `GLOSS_SYSTEM_PROMPT`/`GLOSS_HUMAN_PROMPT` so the hash is derived from it.
- Existing rows stay in SQLite but can never match the new key (versioned key), so no schema migration was needed and `backend/db.py` is unchanged.
- `test_lookup_gloss_different_model_does_not_serve_stale_gloss` seeds the cache under another model and asserts the model is called; `uv run pytest tests/test_chains.py tests/test_db.py && uv run ruff check . && uv run ruff format --check . && uv run pyright .` → exit 0.
- Prefer a derived version (model name plus prompt hash) over a manually bumped constant if it stays simple.
- Only the user may add `# type: ignore` or similar comments.
