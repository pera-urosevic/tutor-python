# Add main app shell

## Description

Create `app/main.py` with a `TutorApp` composing `Reader` and `Inspector`, keyboard bindings for `q`, `tab`, `left`/`right`, and `n`/`p`, and a `main()` that runs the app with a bundled sample story so the TUI can be launched before the LLM flow exists.

## Files

- `app/main.py`
- `tests/test_main.py`

## Checklist

- [ ] Define `TutorApp` with a horizontal layout of `Reader` and `Inspector`
- [ ] Bind `q`, `tab`, `left`/`right`, and `n`/`p`; no mouse bindings
- [ ] Forward cursor movement to the reader and selection changes to the inspector
- [ ] Add `main()` running the app with a small sample `StoryPayload`
- [ ] Write the unit tests listed under Tests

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
