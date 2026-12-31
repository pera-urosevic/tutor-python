# Read the current sentence with `s` [DONE]

## Description

Bind `s` to an action that renders the current sentence as text and plays it through the same background audio pipeline, reusing the exclusive worker so navigating away cancels stale playback.

## Files

- `app/main.py`
- `tests/test_main.py`

## Checklist

- [x] Bind `s` to `action_read_sentence`
- [x] Send the full sentence text through the synthesis/play worker
- [x] Show a toast when audio is unavailable
- [x] Write the unit tests listed under Tests

## Verification

- Command: `none`
- Expect: `manual`
- Manual: Place the cursor in a sentence, press `s`, and confirm the whole sentence plays; move to another sentence mid-playback and press `s` again to confirm the old playback is cancelled.

## Tests

- File: `tests/test_main.py`
- Command: `uv run pytest tests/test_main.py`
- Cases (audio mocked):
  - `s` is bound to `action_read_sentence`
  - the full current sentence text is sent through the worker
  - a second press cancels stale playback (shared exclusive worker)
  - a toast is shown when audio is unavailable

## Notes

Requires tasks 014 and 019. Share the worker helper with the word action; do not duplicate synthesis logic. Run the project checks before completion.

- Added `Binding("s", "read_sentence", ...)` and `TutorApp.action_read_sentence`, which captures the selected sentence on the UI thread and starts `_read_sentence(sentence.text)`.
- Both `_pronounce` and `_read_sentence` are `@work(thread=True, exclusive=True, group="speak")`, so any new read/pronounce press cancels stale playback. Synthesis/playback lives in the shared `_speak(text)` helper used by both actions; it toasts "Audio unavailable" when synthesis returns nothing or playback reports `NO_BACKEND`.
- Tests in `tests/test_main.py`: `s` binding, full sentence text through `synthesize`/`play`, shared exclusive worker group for repeated `s` and Enter presses, and the unavailable-audio toast. `uv run pytest tests/test_main.py` → 20 passed; full suite `uv run pytest` → 95 passed; `uv run ruff check .`, `uv run ruff format --check .`, `uv run pyright .` → clean.
- Manual note: the cancellation path is covered by the shared worker group check; audible sentence playback still needs a quick confirmation on a machine with an audio backend.
