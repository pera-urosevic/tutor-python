# Resolve prefixed word glosses [DONE]

## Description

Some languages attach prefixes to words, and the model glosses them as separate entries (`pre` + `fix`), while the reader tokenizes on whitespace (`prefix`), so `find_gloss` never matches and the inspector shows no translation. Fix this in two complementary steps: resolve a token against adjacent glosses whose concatenation equals it, and re-gloss any token still unresolved through the existing sentence-context lookup, including for generated stories.

## Files

- `app/web/service.py`
- `tests/web/test_selection.py`
- `tests/web/test_gloss_lookup.py`
- `tests/web/test_story_flow.py`

## Checklist

- [x] Add a resolver in `app/web/service.py` that returns the exact normalized-surface gloss first, then merges adjacent glosses whose concatenated normalized surfaces equal the token (check: unit test resolves `prefix` from adjacent `pre` + `fix`)
- [x] Use the resolver in `find_gloss` so `/select` renders a translation for split-prefix tokens (check: `/select` response for a seeded story sentence contains the merged translation)
- [x] In `gloss_story`, re-gloss tokens the resolver cannot match via `lookup_missing_gloss(sentence.text, token)` and append the result with `surface` set to the token (check: mocked lookup test appends exactly one gloss per unmatched token)
- [x] Run `gloss_story` on generated stories before saving in `StoryGenerator._generate` (check: mocked test asserts the saved payload contains the repaired glosses)
- [x] Cover exact-match priority, non-adjacent glosses not merging, overshooting concatenation, and a `None` fallback (check: `uv run pytest tests/web/test_selection.py tests/web/test_gloss_lookup.py tests/web/test_story_flow.py -q` exits 0)

## Verification

- Command: `uv run pytest tests/web/test_selection.py tests/web/test_gloss_lookup.py tests/web/test_story_flow.py -q`
- Expect: `exit 0`
- Manual: `none`

## Notes

- Merge semantics: merged `surface` is the token, `lemma` and `pos` come from the stem (last) gloss, and `translation` joins the parts in reading order with single spaces.
- When the contextual lookup returns a gloss whose surface differs from the token, store it with `surface` set to the token so a later exact match succeeds.
- Do not change the prompts or the SQLite cache key, and do not reintroduce lazy lookup in `/select`; the repair happens during story generation or upload.
- Do not change `app/text.py` normalization in this task; language-specific punctuation and diacritic handling is out of scope.
- Before completion run `uv run ruff check .`, `uv run ruff format --check .`, and `uv run pyright .`.

- Item 1: added `resolve_gloss` (exact match first, then order-aware adjacent merge resetting on a non-prefix) and made `find_gloss` delegate to it in `app/web/service.py`; added `test_find_gloss_merges_adjacent_prefix_glosses` to `tests/web/test_selection.py`. `uv run pytest tests/web/test_selection.py -q` → 11 passed.
- Item 2: added `make_prefix_story`, the `prefix_client` fixture, and `test_selecting_split_prefix_word_returns_merged_gloss` to `tests/web/test_selection.py`. `uv run pytest tests/web/test_selection.py -q` → 12 passed.
- Item 3: `gloss_story` now skips tokens the resolver matches (exact or merged) and appends fallback glosses with `surface=token`; added `test_gloss_story_relosses_only_unmatched_tokens` to `tests/web/test_story_upload.py`. `uv run pytest tests/web/test_story_upload.py -q` → 13 passed.
- Item 4: `StoryGenerator._generate` now saves `gloss_story(self.settings, story)`; added an autouse `lookup_gloss` fake and `test_generated_story_is_glossed_before_saving` to `tests/web/test_story_flow.py`. `uv run pytest tests/web/test_story_flow.py -q` → 10 passed.
- Item 5: added exact-match priority, non-adjacent, overshoot, and no-match tests to `tests/web/test_selection.py`. `uv run pytest tests/web/test_selection.py tests/web/test_gloss_lookup.py tests/web/test_story_flow.py -q` → 39 passed. Full checks: `uv run ruff check .` → passed; `uv run ruff format --check .` → 79 files formatted (collapsed one multi-line `WordGloss` in the new prefix fixture); `uv run pyright .` → 0 errors; `uv run pytest -q` → 147 passed.
