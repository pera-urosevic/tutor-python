# Hide the API key from the Settings repr [DONE]

## Description

The `Settings` dataclass repr includes `ai_key`, so any log or traceback that prints `Settings` leaks the secret. Mark the field `repr=False` and test it.

## Files

- `backend/config.py` (`Settings`)
- `tests/test_config.py`

## Checklist

- [x] Declare `ai_key` with `field(repr=False)` (check: `repr(Settings(ai_key="secret"))` does not contain the secret)
- [x] Add a regression test (check: the test fails if the field becomes visible again)

## Verification

- Command: `uv run pytest tests/test_config.py && uv run ruff check . && uv run ruff format --check . && uv run pyright .`
- Expect: `exit 0`
- Manual: `none`

## Notes

- `ai_key` keeps its `default_factory` and gains `repr=False`; `test_ai_key_is_hidden_from_repr` asserts the secret is not in `repr(Settings(...))`.
- `uv run pytest tests/test_config.py && uv run ruff check . && uv run ruff format --check . && uv run pyright .` → exit 0.
- Do not change how the key is stored or loaded; that is task 086.
- Only the user may add `# type: ignore` or similar comments.
