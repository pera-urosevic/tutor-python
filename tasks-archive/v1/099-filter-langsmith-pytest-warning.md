# Filter langsmith deprecation warning from pytest [DONE]

## Description

`uv run pytest` reports 17 identical `DeprecationWarning`s from the third-party `langsmith` package: it calls `asyncio.iscoroutinefunction`, which is deprecated in Python 3.15 and slated for removal in 3.16. None of the warnings come from project code. Add a targeted pytest filter so only this langsmith deprecation is ignored, while warnings from our own code stay visible. Upgrading langsmith does not fix it (0.17.0 still uses the deprecated call).

## Files

- `pyproject.toml`

## Checklist

- [x] Add `filterwarnings` under `[tool.pytest.ini_options]` in `pyproject.toml` with `"ignore:'asyncio.iscoroutinefunction' is deprecated:DeprecationWarning:langsmith"`
- [x] Run `uv run pytest -q` and confirm the warnings summary is gone

## Verification

- Command: `uv run pytest -q`
- Expect: `exit 0`, output contains `passed`, and no `warnings summary` section
- Manual: none

## Notes

- Scope the filter with the `:langsmith` module suffix so deprecations raised by project code or other libraries still surface. Do not use `-p no:warnings` or a blanket `ignore::DeprecationWarning`.
- The warning text is `'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead`.
- The filter has already been applied locally, so check `pyproject.toml` first and do not add a duplicate entry.
- The test count may change over time; the key expectation is zero warnings.
- Applied: `filterwarnings` with the langsmith-scoped deprecation filter is in `[tool.pytest.ini_options]`; `uv run pytest -q` → 214 passed, no warnings summary.
