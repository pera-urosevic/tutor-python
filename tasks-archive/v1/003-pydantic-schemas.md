# Add Pydantic schemas [DONE]

## Description

Add `app/schemas.py` with the `WordGloss`, `SentencePayload`, and `StoryPayload` models from PLAN.md, plus a `normalized_surface` helper on `WordGloss` used to match LLM glosses against the reader's own tokenizer.

## Files

- `app/schemas.py`
- `tests/test_schemas.py`

## Checklist

- [x] Define `WordGloss` with `surface`, `lemma`, `translation`, `pos`, and optional `pronunciation`
- [x] Define `SentencePayload` with `text` and `glosses`
- [x] Define `StoryPayload` with `title`, `target_lang`, `native_lang`, and `sentences`
- [x] Add `WordGloss.normalized_surface` returning the lowercased, punctuation-stripped surface
- [x] Validate a sample payload
- [x] Unit tests in `tests/test_schemas.py` (backfilled by `tasks/backfill-tests.md`)

## Verification

- Command: `python3 -c "from app.schemas import StoryPayload; s = StoryPayload(title='t', target_lang='es', native_lang='en', sentences=[{'text': 'Hola, mundo.', 'glosses': [{'surface': 'Hola,', 'lemma': 'hola', 'translation': 'hello', 'pos': 'INTJ'}]}]); assert s.sentences[0].glosses[0].normalized_surface == 'hola'"`
- Expect: `exit 0`
- Manual: `none`

## Tests

- File: `tests/test_schemas.py`
- Command: `uv run pytest tests/test_schemas.py`
- Cases:
  - required `WordGloss` fields are enforced and `pronunciation` defaults to `None`
  - `normalized_surface` lowercases and strips ASCII punctuation
  - `SentencePayload` nests `WordGloss` objects
  - `StoryPayload` round-trips through `model_dump_json()`/`model_validate_json()`
  - a missing required field raises `ValidationError`

## Notes

Keep the field names exactly as in PLAN.md. Do not add tokenizer logic here beyond `normalized_surface`. Run the project checks before completion.

- Created `app/schemas.py` with `WordGloss`; `uv run python -c "from app.schemas import WordGloss; ..."` → exit 0; `ruff check .` and `ruff format --check .` pass (pyright not installed).
- Added `SentencePayload` (text, glosses) to `app/schemas.py`; `uv run python -c "from app.schemas import SentencePayload; ..."` → exit 0; ruff checks pass.
- Added `StoryPayload` (title, target_lang, native_lang, sentences) to `app/schemas.py`; `uv run python -c "from app.schemas import StoryPayload; ..."` → exit 0; ruff checks pass.
- Added `WordGloss.normalized_surface` (lower + `strip(string.punctuation)`); `uv run python -c "from app.schemas import WordGloss; ..."` → exit 0; ruff checks pass.
- Validated a sample `StoryPayload`; `uv run python -c "...; assert s.sentences[0].glosses[0].normalized_surface == 'hola'"` → exit 0; ruff checks pass. All items complete.
