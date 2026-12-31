# Cache resolved glosses during glossing [DONE]

## Description

`gloss_story` only called the gloss lookup for words the story had no gloss for, so glosses already returned by the story LLM were never written to the `glosses` cache table; only fallback lookups were cached. After a fresh generation the cache stayed empty, which starves Words mode (it draws distractors from that table) and prevents lookups from reusing generated glosses. Persist every resolved gloss under the sentence cache key, but only when that word/context pair is not already cached.

## Files

- `backend/web/service.py` (`_cache_gloss`, `gloss_story`)
- `tests/web/test_story_upload.py`

## Checklist

- [x] Add a `_cache_gloss` helper that computes `chains.gloss_cache_key(settings, sentence)` and writes only when `Database.get_gloss` returns nothing
- [x] Call it from `gloss_story` for every resolved token gloss, including glosses already present in the payload
- [x] Add a test that payload glosses are cached without any LLM lookup (check: the patched lookup would fail if called)
- [x] Add a test that an existing cache entry is kept while other words in the sentence are added

## Verification

- Command: `uv run pytest tests/web/test_story_upload.py -q && uv run ruff check . && uv run ruff format --check . && uv run pyright .`
- Expect: `exit 0`
- Manual: `none`

## Notes

- The cache row is keyed by the raw token and the sentence context hash; `put_gloss` uses `INSERT OR REPLACE`, so the get-before-put guard is what preserves existing entries.
- Tokens that resolve to no gloss at all are still skipped; nothing is cached for them.
- Only the user may add `# type: ignore` or similar comments.
- Full suite after the change: 207 passed.
