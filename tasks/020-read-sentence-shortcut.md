# Read the current sentence with `s`

## Description

Bind `s` to an action that renders the current sentence as text and plays it through the same background audio pipeline, reusing the exclusive worker so navigating away cancels stale playback.

## Files

- `app/main.py`
- `tests/test_main.py`

## Checklist

- [ ] Bind `s` to `action_read_sentence`
- [ ] Send the full sentence text through the synthesis/play worker
- [ ] Show a toast when audio is unavailable
- [ ] Write the unit tests listed under Tests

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
