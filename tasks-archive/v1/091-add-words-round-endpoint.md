# Add Words round endpoint [DONE]

## Description

Add the backend for the Words learning mode: `GET /api/words/round` picks a random saved story, a random sentence, and a random non-punctuation word from that sentence as the goal. It also picks five distinct distractor words from the gloss cache for the story's language pair, returns six shuffled options including the answer, and exposes the sentence tokens with the goal token index so the frontend can render a blank.

## Files

- `backend/db.py`
- `backend/web/api.py`
- `tests/test_db.py`
- `tests/web/test_words_round.py`

## Checklist

- [x] Add a `Database` method that returns up to a requested number of distinct random gloss tokens for a target/native language pair while excluding given normalized words (check: `tests/test_db.py` covers language filtering, exclusion, distinctness, and the requested limit)
- [x] Add `GET /api/words/round` with response models returning `story_id`, `story_title`, `direction`, `sentence_tokens`, `goal_index`, `options`, and `answer` (check: `tests/web/test_words_round.py` asserts the goal token is at `goal_index` and the sentence tokens join back to the stored sentence)
- [x] Build each round from one random playable story/sentence and return exactly six unique options containing the answer plus five gloss-cache distractors in shuffled order (check: endpoint tests assert six options, uniqueness, answer membership, and non-answer membership in the gloss cache)
- [x] Return a clear `404` when no playable story exists and a clear `409` when fewer than five usable distractor glosses exist (check: endpoint tests cover both cases and their error text)
- [x] Run the backend checks (check: `uv run pytest tests/test_db.py tests/web/test_words_round.py -q`, `uv run ruff check .`, `uv run ruff format --check .`, and `uv run pyright .` all exit 0)

## Verification

- Command: `uv run pytest tests/test_db.py tests/web/test_words_round.py -q && uv run ruff check . && uv run ruff format --check . && uv run pyright .`
- Expect: `exit 0`
- Manual: `none`

## Notes

- Use only saved stories and the existing `glosses` table; do not call an LLM, generate a story, or add persistence for rounds.
- Treat a word as playable when `normalize(token)` is non-empty, so punctuation-only tokens are never the goal. Do not require the goal token to already have a gloss.
- Distractor tokens must come from the selected story's `target_lang`/`native_lang`, must be distinct after normalization, and must not equal the normalized answer.
- The correct answer is returned to the client for local validation; this app is single-user and loopback-only.
- Keep tabs, double quotes, and the existing API/error style. Do not change existing `/api` endpoints or story behavior.
- Task 092 consumes this endpoint; coordinate field names before starting it.
- Applied: added `Database.random_gloss_tokens` (language-pair filtered, normalized distinct candidates, exclusion, random sample up to limit) and `GET /api/words/round` via `build_words_round` with `WordsRoundResponse`; returns 404 `WORDS_NO_STORY_TEXT` when no story has a playable word and 409 `WORDS_NOT_ENOUGH_GLOSSES_TEXT` when fewer than five distractors exist.
- Tests: added `test_random_gloss_tokens_filters_dedupes_excludes_and_limits` and `tests/web/test_words_round.py` (6 endpoint cases). Checks: `uv run pytest tests/test_db.py tests/web/test_words_round.py -q` → 32 passed; full `uv run pytest -q` → 203 passed; `uv run ruff check .` → passed; `uv run ruff format --check .` → 125 files formatted; `uv run pyright .` → 0 errors, 0 warnings.
- Updated `PLAN.md` with the endpoint and Words round behavior.
