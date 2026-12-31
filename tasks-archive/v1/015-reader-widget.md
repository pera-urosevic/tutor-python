# Add reader widget [DONE]

## Description

Create `app/widgets/reader.py` with a `Reader` widget that renders a `StoryPayload` as sentences of selectable word spans, keeps a reactive cursor over `(sentence, token)`, highlights only the selected word, and exposes `move_next()`/`move_prev()`.

## Files

- `app/widgets/reader.py`
- `tests/widgets/test_reader.py`

## Checklist

- [x] Render the story by tokenizing each sentence with `app.text.tokenize`
- [x] Track the cursor with reactive attributes and highlight the selected word
- [x] Implement `move_next()`/`move_prev()` clamped to the story bounds
- [x] Expose the selected token and its sentence for the app
- [x] Write the unit tests listed under Tests

## Verification

- Command: `python3 -c "from app.widgets.reader import Reader; print('ok')"`
- Expect: `output contains ok`
- Manual: Mount the widget in the app from task 017 and confirm the highlight follows the cursor.

## Tests

- File: `tests/widgets/test_reader.py`
- Command: `uv run pytest tests/widgets/test_reader.py`
- Cases (using `App.run_test()` with a host app):
  - every sentence is rendered as tokenized word spans
  - the cursor starts on the first word
  - `move_next()` advances and clamps at the end
  - `move_prev()` moves back and clamps at the start
  - only the selected word is highlighted
  - the selected token and its sentence are exposed to the app

## Notes

Requires tasks 003 and 004. Keyboard only: no mouse or `@click` handlers. Run the project checks before completion.

- Added `Reader` with reactive `(sentence, token)` cursor, Rich Text word highlighting, clamped `move_next()`/`move_prev()`, and `selected_token`/`selected_sentence` accessors plus `tests/widgets/test_reader.py`. Verified with `uv run pytest tests/widgets/test_reader.py` (6 passed), `ruff check .`, `ruff format --check .`, and `pyright .` (all clean).
