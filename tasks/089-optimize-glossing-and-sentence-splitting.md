# Optimize glossing and sentence splitting [DONE]

## Description

`resolve_gloss` rescans the full gloss list for every token and rebuilds a `SentencePayload` per token, and each lookup opens a new database connection. The merge heuristic concatenates surfaces in list order (O(n²) string building) and only matches hyphen-joined words by accident when the LLM's gloss order differs from token order. `split_sentences` splits only after `.`, `!`, or `?` followed by whitespace, so newline-separated or unpunctuated text becomes one huge sentence, and it breaks on abbreviations such as "Mr. Smith". Index glosses by normalized surface, reuse one connection and model, split on newlines, and make the merge order-independent.

## Files

- `backend/web/service.py` (`resolve_gloss`, `gloss_story`, `lookup_missing_gloss`)
- `backend/text.py` (`split_sentences`)
- `tests/test_text.py`
- `tests/web/test_gloss_lookup.py`

## Checklist

- [x] Index glosses by normalized surface instead of rescanning the list per token (check: resolution uses a dict lookup)
- [x] Reuse one connection and model across the loop (check: no per-token setup remains)
- [x] Make hyphenated gloss merging order-independent (check: tests with shuffled gloss order produce the same result)
- [x] Split sentences on newlines as well (check: newline-separated text yields multiple sentences)
- [x] Handle abbreviations such as "Mr. Smith" (check: the sentence is not split after `Mr.`)

## Verification

- Command: `uv run pytest tests/test_text.py tests/web/test_gloss_lookup.py && uv run ruff check . && uv run ruff format --check . && uv run pyright .`
- Expect: `exit 0`
- Manual: `none`

## Notes

- `_gloss_index` builds the normalized-surface dict once per sentence; `_resolve_gloss` uses it for exact matches and falls back to `_merged_gloss`, which tiles the token with the shortest contiguous gloss window in any order (the existing non-adjacent test still passes).
- `gloss_story` no longer rebuilds a `SentencePayload` per token; the single `Database` and the cached chat model stay for the whole loop.
- `split_sentences` moved to `backend/text.py`, splits on newlines, and rejoins after abbreviations (`Mr.`, `Dr.`, `e.g.`, ...); `backend.web.service` re-exports it.
- New tests in `tests/test_text.py`: newline splitting, abbreviation handling, and merged-gloss order independence. Full suite: 196 passed.
- `uv run pytest tests/test_text.py tests/web/test_gloss_lookup.py && uv run ruff check . && uv run ruff format --check . && uv run pyright .` → exit 0.
- This overlaps with tasks 074 (connection reuse) and 076 (model reuse); keep the shared changes coherent.
- Do not change the public gloss response shape.
- Only the user may add `# type: ignore` or similar comments.
