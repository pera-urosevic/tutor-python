# Add tokenization helpers [DONE]

## Description

Add `app/text.py` with `tokenize(text)` and `normalize(token)`. The reader uses `tokenize` to split a sentence into selectable words while keeping punctuation attached, and both the reader and the fallback chain use `normalize` to match a token to a gloss.

## Files

- `app/text.py`

## Checklist

- [x] Implement `tokenize(text)` splitting on whitespace without dropping punctuation
- [x] Implement `normalize(token)` lowercasing and stripping surrounding punctuation
- [x] Confirm punctuation-attached tokens normalize to the bare word

## Verification

- Command: `python3 -c "from app.text import tokenize, normalize; assert tokenize('Hola, mundo.') == ['Hola,', 'mundo.']; assert normalize('Hola,') == 'hola'"`
- Expect: `exit 0`
- Manual: `none`

## Notes

Both `app/widgets/reader.py` and `app/chains.py` must import these helpers; do not duplicate the logic. Run the project checks before completion.

- Created `app/text.py` with `tokenize` (whitespace split). Ran `python3 -c "from app.text import tokenize; assert tokenize('Hola, mundo.') == ['Hola,', 'mundo.']"` → exit 0.
- Added `normalize` (lowercase + strip punctuation via `string.punctuation`). Ran `python3 -c "from app.text import normalize; assert normalize('Hola,') == 'hola'"` → exit 0.
- Ran the full task command (`tokenize` + `normalize` assertions) → exit 0. `ruff check .` and `ruff format --check .` pass; `pyright --pythonpath .venv/bin/python .` → 0 errors (bare `pyright .` misses the project venv's packages).
