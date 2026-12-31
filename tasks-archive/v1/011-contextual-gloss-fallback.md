# Add contextual gloss fallback [DONE]

## Description

Add `lookup_gloss(settings, db, sentence, token)` to `app/chains.py`: return a cached gloss when present, otherwise ask the model with the full sentence context, retry once on failure, cache the result, and return `None` if both attempts fail.

## Files

- `app/chains.py`
- `tests/test_chains.py`

## Checklist

- [x] Compute `context_hash` from the sentence text
- [x] Return the cached gloss on a database hit
- [x] On a miss, run `prompt | build_chat_model(settings).with_structured_output(WordGloss)` with one retry
- [x] Cache and return the gloss, or return `None` after the second failure
- [x] Unit tests in `tests/test_chains.py` (backfilled by `tasks/backfill-tests.md`)

## Verification

- Command: `none`
- Expect: `manual`
- Manual: With a local model running, look up an unmapped inflection twice and confirm the second call is served from SQLite.

## Tests

- File: `tests/test_chains.py`
- Command: `uv run pytest tests/test_chains.py`
- Cases:
  - a cached gloss is returned without calling the model
  - a miss calls the model with the full sentence and token, then caches the result
  - a different sentence context misses the cache
  - one failure is retried and the second attempt succeeds
  - two failures return `None` and cache nothing

## Notes

Requires tasks 007 and 009. Do not let a model error escape to the UI from here. Run the project checks before completion.

- Items 1-4: added `import hashlib`, `Database`/`WordGloss` imports, `GLOSS_PROMPT`, and `lookup_gloss(settings, db, sentence, token)` in `app/chains.py` (`context_hash = sha256(sentence)`, early return on a SQLite hit, two-attempt `try/except` around `GLOSS_PROMPT | build_chat_model(settings).with_structured_output(WordGloss)`, cache on success, `None` after the second failure). Checks: `uv run ruff check .`, `uv run ruff format --check .`, `uv run pyright .` → all pass. Local check (pre-seeded cache row) → `cache hit ok`. Manual: with `Gemma4` on llama-swap, `"El niño corría por el parque."`/`"corría"` → first call glossed by the model and stored; second call with `build_chat_model` patched to raise returned the SQLite row (no pronunciation, as it is not persisted). Note: ruff flagged `S112` for `continue` in `except`; restructured to `gloss = None` + `if gloss is not None`.
