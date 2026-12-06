# Add mpv fallback and silent mode

## Description

Add `play(path)` to `app/audio.py` that tries `sounddevice`, falls back to the local `mpv` binary, and otherwise reports silent mode so the app can show a notice instead of crashing.

## Files

- `app/audio.py`

## Checklist

- [ ] Define a `PlaybackResult` enum with `PLAYED`, `NO_BACKEND`, and `FAILED`
- [ ] Implement `play(path)` trying sounddevice first, then `mpv --no-video`
- [ ] Return `NO_BACKEND` when neither is available, without raising

## Verification

- Command: `none`
- Expect: `manual`
- Manual: Run `play()` on a WAV with each backend available/unavailable and confirm the returned status matches.

## Notes

Requires task 013. mpv is invoked as a subprocess, never a network stream. Run the project checks before completion.
