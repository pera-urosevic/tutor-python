# Filter stories by the configured language [DONE]

## Description

The default Stories view and the Words round read every story in the database regardless of `settings.target_lang`/`native_lang`, and Words built its distractors from the served story's language pair. After switching languages, an old-language story could still be shown or played. Filter story reads by the configured pair, and build Words distractors from the configured pair while keeping the existing 404 when no matching story exists.

## Files

- `backend/db.py` (`latest_story`, `list_stories`)
- `backend/web/api.py` (`latest_story`, `story_summaries`, `build_words_round`, delete handler)
- `tests/test_db.py`
- `tests/web/test_api_read.py`
- `tests/web/test_words_round.py`

## Checklist

- [x] Add optional `target_lang`/`native_lang` parameters to `Database.latest_story` and `Database.list_stories` (check: unfiltered calls keep the old behavior)
- [x] Pass the configured pair from the API helpers and the delete handler
- [x] Restrict `build_words_round` to matching stories and fetch distractors for the configured pair (check: returns the existing 404 message when none match)
- [x] Add tests for language filtering in the database, the Stories API, and the Words round

## Verification

- Command: `uv run pytest tests/test_db.py tests/web/test_api_read.py tests/web/test_words_round.py -q && uv run ruff check . && uv run ruff format --check . && uv run pyright .`
- Expect: `exit 0`
- Manual: `none`

## Notes

- `GET /api/story?story_id=<id>` still loads the requested story by id and lists all summaries; only the default Stories path, the delete flow, and the Words round were filtered.
- Two existing tests used made-up `xx`/`yy` story languages; they now use the configured `es`/`en` pair because their purpose is glossing/prefix merging, not language filtering.
- Only the user may add `# type: ignore` or similar comments.
- Full suite after the change: 207 passed.
