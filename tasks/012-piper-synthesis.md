# Add Piper synthesis

## Description

In `app/audio.py`, add a stable `cache_key(text, voice, engine)`, a `cache_path(...)` helper under the configured cache directory, and `synthesize(...)` invoking the local `piper` binary via `subprocess` and reusing an existing cached WAV.

## Files

- `app/audio.py`
- `tests/test_audio.py`

## Checklist

- [ ] Implement `cache_key` as a SHA-256 of `text|voice|engine`
- [ ] Implement `cache_path(cache_dir, text, voice, engine)` returning `<cache_dir>/audio/<key>.wav`
- [ ] Implement `synthesize(...)` running `piper --model ... --output_file ...` when the file is missing
- [ ] Return `None` when the `piper` binary or voice model is unavailable
- [ ] Write the unit tests listed under Tests

## Verification

- Command: `python3 -c "from app.audio import cache_key; assert cache_key('hola', 'v', 'piper') == cache_key('hola', 'v', 'piper'); assert cache_key('hola', 'v', 'piper') != cache_key('hola,', 'v', 'piper')"`
- Expect: `exit 0`
- Manual: With Piper and a voice model installed, synthesize a word and confirm the WAV file is created once and reused.

## Tests

- File: `tests/test_audio.py`
- Command: `uv run pytest tests/test_audio.py`
- Cases:
  - `cache_key` is stable for identical text/voice/engine
  - `cache_key` changes when text, voice, or engine changes
  - `cache_path` returns `<cache_dir>/audio/<key>.wav`
  - `synthesize` reuses an existing WAV without running Piper
  - `synthesize` invokes `piper --model ... --output_file ...` on a miss (subprocess mocked)
  - `synthesize` returns `None` when the binary or voice model is unavailable
  - a failed synthesis leaves no partial WAV at the final path

## Notes

Never call an online TTS service. Write to a temporary file and rename, so a killed process cannot leave a corrupt cache entry. Run the project checks before completion.
