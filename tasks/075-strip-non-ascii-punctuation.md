# Strip non-ASCII punctuation when normalizing tokens [DONE]

## Description

`normalize` and `WordGloss.normalized_surface` strip only `string.punctuation`, which is ASCII-only. Tokens such as `¿Hola,` or `“Bien”,` keep the leading `¿` or the curly quotes, so they never equal a gloss surface `Hola` / `Bien`. With the default target language `es`, the first word of every question or exclamation and every quoted word shows "Could not look up this word." Normalize to NFC and strip punctuation by Unicode category.

## Files

- `backend/text.py` (`normalize`)
- `backend/schemas.py` (`WordGloss.normalized_surface`)
- `tests/test_text.py`
- `tests/test_schemas.py`

## Checklist

- [x] Replace `string.punctuation` stripping with a Unicode-category check after NFC normalization (check: one shared helper is used by both call sites)
- [x] Add tests covering `¿`, `¡`, `“ ”`, `« »`, and `…` (check: `resolve_gloss` matches `Hola` and `Bien` for `¿Hola, cómo estás? “Bien”, dijo.`)
- [x] Run the text and schema tests (check: `uv run pytest tests/test_text.py tests/test_schemas.py` exits 0)

## Verification

- Command: `uv run pytest tests/test_text.py tests/test_schemas.py && uv run ruff check . && uv run ruff format --check . && uv run pyright .`
- Expect: `exit 0`
- Manual: `none`

## Notes

- Do not change tokenization or sentence splitting here; that is task 089.
- Keep the helper in one place instead of duplicating the logic.
- Only the user may add `# type: ignore` or similar comments.
- Added `strip_punctuation` to `backend/text.py`: NFC-normalizes, then strips leading/trailing characters whose Unicode category starts with `P`. `normalize` and `WordGloss.normalized_surface` both call it and `string` is no longer imported. Inner punctuation (e.g. `don't`) is kept; non-punctuation symbols (e.g. `$`) are no longer stripped since `string.punctuation` is gone.
- Tests cover `¿ ¡ “ ” « » …`, NFC composition, and `resolve_gloss` matching `Hola`/`Bien` from `¿Hola, cómo estás? “Bien”, dijo.`
- `uv run pytest tests/test_text.py tests/test_schemas.py && uv run ruff check . && uv run ruff format --check . && uv run pyright .` → exit 0 (17 passed; ruff, format and pyright clean).
