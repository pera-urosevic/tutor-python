# Add inspector widget [DONE]

## Description

Create `app/widgets/inspector.py` with an `Inspector` widget and a `ShowGloss` message that renders the selected word's lemma, translation, part of speech, and optional pronunciation, plus loading and error states.

## Files

- `app/widgets/inspector.py`
- `tests/widgets/test_inspector.py`

## Checklist

- [x] Define `Inspector` as a `Static` widget
- [x] Define a `ShowGloss` message carrying an optional gloss, a loading flag, and an optional error
- [x] Render every `WordGloss` field with a placeholder for missing pronunciation
- [x] Render the loading and error states
- [x] Write the unit tests listed under Tests

## Verification

- Command: `python3 -c "from app.widgets.inspector import Inspector, ShowGloss; print('ok')"`
- Expect: `output contains ok`
- Manual: Send a `ShowGloss` message from the app and confirm each state renders.

## Tests

- File: `tests/widgets/test_inspector.py`
- Command: `uv run pytest tests/widgets/test_inspector.py`
- Cases (using `App.run_test()` with a host app):
  - `ShowGloss` carries the gloss, loading flag, and error
  - lemma, translation, part of speech, and pronunciation are rendered
  - a missing pronunciation renders a placeholder
  - the loading state renders
  - the error state renders

## Notes

Requires task 003. The inspector must only be updated from the main thread via messages. Run the project checks before completion.
- Implemented `Inspector`/`ShowGloss`; `uv run pytest tests/widgets/test_inspector.py` → 5 passed; `ruff check .`, `ruff format --check .`, `pyright .`, and full `uv run pytest` (75 passed) all clean.
