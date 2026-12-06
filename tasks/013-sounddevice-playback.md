# Add sounddevice playback

## Description

Add WAV playback to `app/audio.py` using `sounddevice`: read the file with the stdlib `wave` module, convert samples to a numpy array, and play synchronously from the caller's thread.

## Files

- `app/audio.py`

## Checklist

- [ ] Read WAV frames with `wave` and build a numpy array
- [ ] Play through `sounddevice` and wait for completion
- [ ] Expose `sounddevice_available()` that returns `False` when PortAudio is missing

## Verification

- Command: `none`
- Expect: `manual`
- Manual: Play a generated WAV with the function and confirm audio is audible; hide PortAudio and confirm availability is `False` instead of an exception.

## Notes

Requires task 012 for a WAV file. Do not import sounddevice in a way that crashes the app when PortAudio is absent. Run the project checks before completion.
