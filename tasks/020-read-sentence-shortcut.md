# Read the current sentence with `s`

## Description

Bind `s` to an action that renders the current sentence as text and plays it through the same background audio pipeline, reusing the exclusive worker so navigating away cancels stale playback.

## Files

- `app/main.py`

## Checklist

- [ ] Bind `s` to `action_read_sentence`
- [ ] Send the full sentence text through the synthesis/play worker
- [ ] Show a toast when audio is unavailable

## Verification

- Command: `none`
- Expect: `manual`
- Manual: Place the cursor in a sentence, press `s`, and confirm the whole sentence plays; move to another sentence mid-playback and press `s` again to confirm the old playback is cancelled.

## Notes

Requires tasks 014 and 019. Share the worker helper with the word action; do not duplicate synthesis logic. Run the project checks before completion.
