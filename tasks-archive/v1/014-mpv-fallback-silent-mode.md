# Add mpv fallback and silent mode [DONE]

## Description

Add `play(path)` to `app/audio.py` that tries `sounddevice`, falls back to the local `mpv` binary, and otherwise reports silent mode so the app can show a notice instead of crashing.

## Files

- `app/audio.py`
- `tests/test_audio.py`

## Checklist

- [x] Define a `PlaybackResult` enum with `PLAYED`, `NO_BACKEND`, and `FAILED`
- [x] Implement `play(path)` trying sounddevice first, then `mpv --no-video`
- [x] Return `NO_BACKEND` when neither is available, without raising
- [x] Write the unit tests listed under Tests

## Verification

- Command: `none`
- Expect: `manual`
- Manual: Run `play()` on a WAV with each backend available/unavailable and confirm the returned status matches.

## Tests

- File: `tests/test_audio.py`
- Command: `uv run pytest tests/test_audio.py`
- Cases:
  - `PlaybackResult` exposes `PLAYED`, `NO_BACKEND`, and `FAILED`
  - `play()` uses sounddevice when available
  - `play()` falls back to `mpv --no-video` when sounddevice is unavailable
  - `play()` returns `NO_BACKEND` when neither backend exists, without raising
  - `play()` returns `FAILED` when the chosen backend raises

## Notes

Requires task 013. mpv is invoked as a subprocess, never a network stream. Run the project checks before completion.

- Implemented `PlaybackResult` and `play()` in `app/audio.py`: sounddevice via `play_wav`, then `mpv --no-video`; `NO_BACKEND` when neither exists; `FAILED` when the chosen backend raises or mpv exits non-zero.
- Added six unit tests in `tests/test_audio.py` for the enum members, the sounddevice path, the mpv fallback, no backend, and both failure paths.
- `uv run pytest tests/test_audio.py` → 19 passed; `uv run pytest` → 64 passed; `uv run ruff check .` → ok; `uv run ruff format --check .` → ok; `uv run pyright .` → 0 errors.
- Real check: with sounddevice forced unavailable, `mpv --no-video` played a generated WAV over PipeWire and `play()` returned `PLAYED`; sounddevice imported but ALSA playback failed on this machine, and `play()` returned `FAILED` without raising. `NO_BACKEND` is covered by the mocked test.
- Observation: because a broken sounddevice returns `FAILED` instead of falling back to mpv, this machine reports failure even though mpv works. Revisit if fallback-on-failure is preferred.
