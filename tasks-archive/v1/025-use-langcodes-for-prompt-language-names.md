# Use langcodes for prompt language names [DONE]

## Description

Add the `langcodes` dependency and use it in `app/chains.py` to convert `target_lang`/`native_lang` codes into human-readable language names when building story and gloss prompt inputs (e.g. `es` -> `Spanish`). Keep language codes unchanged in config, the database, and `StoryPayload`.

## Files

- `pyproject.toml`
- `app/chains.py`
- `tests/test_chains.py`

## Checklist

- [x] Add `langcodes` to project dependencies in `pyproject.toml` (check: `pyproject.toml` lists `langcodes`)
- [x] Add a small helper in `app/chains.py` that resolves a language code to a display name via `langcodes` and falls back to the raw code when the code cannot be resolved (check: unit test covers a known code and an invalid code)
- [x] Pass resolved language names as the story/gloss prompt `target_lang` and `native_lang` inputs in `app/chains.py` (check: rendered prompts in tests contain the resolved names, not only codes)
- [x] Update/add unit tests in `tests/test_chains.py` for the name resolution and prompt rendering behavior (check: `uv run pytest tests/test_chains.py -q` exits 0)

## Verification

- Command: `uv run pytest tests/test_chains.py -q`
- Expect: `exit 0`
- Manual: `none`

## Notes

- Scope is limited to prompt construction in `app/chains.py`; do not rename or change `target_lang`/`native_lang` fields in `app/config.py`, `app/schemas.py`, `app/db.py`, or stored story payloads.
- Use a `langcodes` display/language name appropriate for a code (e.g. `es` -> `Spanish`); on lookup failure/invalid code, fall back to the raw code (do not raise).
- Adding the dependency will update `uv.lock`; include that lock update as part of implementation.
- Before completion, run the repo-required checks: `uv run ruff check .`, `uv run ruff format --check .`, and `uv run pyright .` (all must pass with no errors or warnings).
- Item 1: added `"langcodes"` to `pyproject.toml` dependencies; `uv run pytest tests/test_chains.py -q` refreshed `uv.lock` and passed (12 passed, exit 0).
- Item 1 (restored): the dependency change was missing from `pyproject.toml`/`uv.lock` in the working tree, so it was re-added as `langcodes[data]` (display names require the `language_data` package) and `uv lock`/`uv sync` updated `uv.lock`.
- Items 2-4: added `language_name()` helper in `app/chains.py` (falls back to the raw code on `ValueError`), passed resolved names into the story/gloss prompt inputs while keeping codes for config/db/cache keys, and added/updated tests. `uv run pytest tests/test_chains.py -q` -> 15 passed, exit 0; `uv run ruff check .`, `uv run ruff format --check .`, and `uv run pyright .` all pass.
