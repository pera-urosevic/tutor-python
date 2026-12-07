# Handle errors and show status

## Description

Add user-visible failure handling across the app: LLM errors show a toast plus an inspector retry hint, TTS/playback failures show a toast while navigation continues, missing audio backends start in silent mode with a notice, and SQLite errors are logged without crashing.

## Files

- `app/main.py`
- `app/audio.py`
- `app/db.py`
- `tests/test_main.py`
- `tests/test_audio.py`
- `tests/test_db.py`

## Checklist

- [ ] Catch LLM errors in the worker and show a toast plus a retry hint in the inspector
- [ ] Show a toast on TTS/playback failures and keep navigation working
- [ ] Display a silent-mode notice when no audio backend is available
- [ ] Log SQLite errors instead of raising them into the UI
- [ ] Write the unit tests listed under Tests

## Verification

- Command: `none`
- Expect: `manual`
- Manual: Stop the local model server and press Enter; rename the Piper binary; hide PortAudio. The app must stay responsive and show the matching notice each time.

## Tests

- Files: `tests/test_main.py`, `tests/test_audio.py`, `tests/test_db.py`
- Command: `uv run pytest`
- Cases:
  - an LLM error shows a toast and a retry hint in the inspector, and the app keeps running
  - a TTS/playback failure shows a toast while navigation still works
  - no audio backend starts silent mode with a visible notice
  - a SQLite error is logged instead of escaping into the UI

## Notes

Requires tasks 014 and 019. Never swallow errors silently; every failure needs a visible or logged message. Run the project checks before completion.
