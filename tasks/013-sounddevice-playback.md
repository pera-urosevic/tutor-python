# Add sounddevice playback [DONE]

## Description

Add WAV playback to `app/audio.py` using `sounddevice`: read the file with the stdlib `wave` module, convert samples to a numpy array, and play synchronously from the caller's thread.

## Files

- `app/audio.py`
- `tests/test_audio.py`

## Checklist

- [x] Read WAV frames with `wave` and build a numpy array
- [x] Play through `sounddevice` and wait for completion
- [x] Expose `sounddevice_available()` that returns `False` when PortAudio is missing
- [x] Write the unit tests listed under Tests

## Verification

- Command: `none`
- Expect: `manual`
- Manual: Play a generated WAV with the function and confirm audio is audible; hide PortAudio and confirm availability is `False` instead of an exception.

## Tests

- File: `tests/test_audio.py`
- Command: `uv run pytest tests/test_audio.py`
- Cases:
  - a WAV file is read into the expected numpy array (write a tiny WAV in `tmp_path`)
  - playback calls `sounddevice.play` and waits for completion (mocked)
  - `sounddevice_available()` returns `False` when PortAudio is missing (import mocked to raise)

## Notes

Requires task 012 for a WAV file. Do not import sounddevice in a way that crashes the app when PortAudio is absent. Run the project checks before completion.

- Implemented `read_wav`, `sounddevice_available` and `play_wav` in `app/audio.py`; added the three unit tests in `tests/test_audio.py`.
- `uv run pytest` → 58 passed; `uv run ruff check .` → ok; `uv run ruff format --check .` → ok; `uv run pyright .` → 0 errors.
- Live playback of a generated 48 kHz WAV returned `True`; the user confirmed it was audible.
