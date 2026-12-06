# Cache gloss lookups

## Description

Add `get_gloss(...)` and `put_gloss(...)` to `Database` keyed by `(target_lang, native_lang, token, context_hash)`, so fallback contextual lookups are not repeated for the same word in the same sentence context.

## Files

- `app/db.py`

## Checklist

- [ ] Add `put_gloss(...)` using `INSERT OR REPLACE`
- [ ] Add `get_gloss(...)` returning `WordGloss | None`
- [ ] Round-trip a gloss and confirm a different context hash misses

## Verification

- Command: `python3 -c "import pathlib, tempfile; from app.db import Database; from app.schemas import WordGloss; g = WordGloss(surface='corre', lemma='correr', translation='runs', pos='VERB'); db = Database(pathlib.Path(tempfile.mkdtemp()) / 't.db'); db.put_gloss('es', 'en', 'corre', 'ctx1', g); assert db.get_gloss('es', 'en', 'corre', 'ctx1') == g; assert db.get_gloss('es', 'en', 'corre', 'ctx2') is None; db.close()"`
- Expect: `exit 0`
- Manual: `none`

## Notes

Store the gloss fields in their own columns per PLAN.md, not as JSON. Run the project checks before completion.
