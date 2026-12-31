# Cache gloss lookups [DONE]

## Description

Add `get_gloss(...)` and `put_gloss(...)` to `Database` keyed by `(target_lang, native_lang, token, context_hash)`, so fallback contextual lookups are not repeated for the same word in the same sentence context.

## Files

- `app/db.py`
- `tests/test_db.py`

## Checklist

- [x] Add `put_gloss(...)` using `INSERT OR REPLACE`
- [x] Add `get_gloss(...)` returning `WordGloss | None`
- [x] Round-trip a gloss and confirm a different context hash misses
- [x] Unit tests in `tests/test_db.py` (backfilled by `tasks/backfill-tests.md`)

## Verification

- Command: `python3 -c "import pathlib, tempfile; from app.db import Database; from app.schemas import WordGloss; g = WordGloss(surface='corre', lemma='correr', translation='runs', pos='VERB'); db = Database(pathlib.Path(tempfile.mkdtemp()) / 't.db'); db.put_gloss('es', 'en', 'corre', 'ctx1', g); assert db.get_gloss('es', 'en', 'corre', 'ctx1') == g; assert db.get_gloss('es', 'en', 'corre', 'ctx2') is None; db.close()"`
- Expect: `exit 0`
- Manual: `none`

## Tests

- File: `tests/test_db.py`
- Command: `uv run pytest tests/test_db.py`
- Cases:
  - `put_gloss()`/`get_gloss()` round-trip on the same key
  - a different context hash misses
  - storing the same key again replaces the row
  - `pronunciation` is not persisted and comes back as `None`

## Notes

Store the gloss fields in their own columns per PLAN.md, not as JSON. Run the project checks before completion.

- Added `put_gloss(...)` to `app/db.py` (`INSERT OR REPLACE` into `glosses`, then commit); verify: put-only round-trip with a replaced row via `.venv/bin/python3` → exit 0; `ruff check`, `ruff format --check`, `pyright --pythonpath .venv/bin/python3` → clean.
- Added `get_gloss(...)` to `app/db.py` (SELECT by the 4-column key, `WordGloss | None`, `surface=token`); verify: task command via `.venv/bin/python3` → exit 0; `ruff check`, `ruff format --check`, `pyright --pythonpath .venv/bin/python3` → clean.
- Round-trip re-verified (same context hash hits, different hash misses) via the task command → exit 0; project checks clean.
