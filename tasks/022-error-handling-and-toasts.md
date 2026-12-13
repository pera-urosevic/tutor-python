# Handle errors and show status [DONE]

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

- [x] Catch LLM errors in the worker and show a toast plus a retry hint in the inspector
- [x] Show a toast on TTS/playback failures and keep navigation working
- [x] Display a silent-mode notice when no audio backend is available
- [x] Log SQLite errors instead of raising them into the UI
- [x] Write the unit tests listed under Tests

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

- `app/main.py`: `_pronounce` catches lookup errors, logs them, toasts the failure, and posts `ShowGloss(error=...Press Enter to retry.)`; `_speak` catches synthesis/playback exceptions and toasts `Audio unavailable`, `Playback failed`, or `Silent mode: no audio backend available`; `on_mount` shows the silent-mode notice when no backend is available; prefetch now logs its errors instead of silently suppressing them.
- `app/audio.py`: added `mpv_available()` and `playback_available()` (sounddevice or mpv).
- `app/db.py`: public methods catch `sqlite3.Error` (and corrupt payloads), log via `app.db`, and return safe defaults instead of raising into the UI.
- Tests: 10 new cases across `tests/test_main.py`, `tests/test_audio.py`, and `tests/test_db.py` covering the LLM toast/retry hint, playback-failure toast with navigation, silent-mode notice, and logged SQLite errors.
- `uv run pytest` → 109 passed; `uv run ruff check .` → ok; `uv run ruff format --check .` → ok; `uv run pyright .` → 0 errors.
- Manual end-to-end check (stop the model server, rename Piper, hide PortAudio) was not run in this environment; the scenarios are covered with mocks in the tests.
