# Add sounddevice playback

## Description

Add WAV playback to `app/audio.py` using `sounddevice`: read the file with the stdlib `wave` module, convert samples to a numpy array, and play synchronously from the caller's thread.

## Files

- `app/audio.py`
- `tests/test_audio.py`

## Checklist

- [ ] Read WAV frames with `wave` and build a numpy array
- [ ] Play through `sounddevice` and wait for completion
- [ ] Expose `sounddevice_available()` that returns `False` when PortAudio is missing
- [ ] Write the unit tests listed under Tests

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
