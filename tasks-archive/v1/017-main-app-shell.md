# Add main app shell [DONE]

## Description

Create `app/main.py` with a `TutorApp` composing `Reader` and `Inspector`, keyboard bindings for `q`, `tab`, `left`/`right`, and `n`/`p`, and a `main()` that runs the app with a bundled sample story so the TUI can be launched before the LLM flow exists.

## Files

- `app/main.py`
- `tests/test_main.py`

## Checklist

- [x] Define `TutorApp` with a horizontal layout of `Reader` and `Inspector`
- [x] Bind `q`, `tab`, `left`/`right`, and `n`/`p`; no mouse bindings
- [x] Forward cursor movement to the reader and selection changes to the inspector
- [x] Add `main()` running the app with a small sample `StoryPayload`
- [x] Write the unit tests listed under Tests

## Verification

- Command: `none`
- Expect: `manual`
- Manual: Run `python3 -m app.main` and confirm the sample story renders, arrows and `n`/`p` move the highlight, and `tab` focuses the inspector.

## Tests

- File: `tests/test_main.py`
- Command: `uv run pytest tests/test_main.py`
- Cases (using `App.run_test()`):
  - `TutorApp` mounts both `Reader` and `Inspector`
  - bindings include `q`, `tab`, `left`/`right`, and `n`/`p`, with no mouse bindings
  - arrow keys and `n`/`p` move the reader cursor
  - `tab` focuses the inspector
  - the sample story renders on mount

## Notes

Requires tasks 015 and 016. The sample story is temporary and replaced in task 023. Run the project checks before completion.
- Added `TutorApp` (horizontal `Reader` + focusable `Inspector`, priority keyboard bindings, gloss sync) and `main()` with `SAMPLE_STORY`, plus `tests/test_main.py`. Manual TUI flow exercised headlessly with `App.run_test()` (render, arrows/`n`/`p`, `tab` focus, `q` exit). `uv run pytest` → 82 passed; `ruff check .`, `ruff format --check .`, `uv run pyright .` → clean.
