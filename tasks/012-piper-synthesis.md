# Add Piper synthesis [DONE]

## Description

In `app/audio.py`, add a stable `cache_key(text, voice, engine)`, a `cache_path(...)` helper under the configured cache directory, and `synthesize(...)` invoking the local `piper` binary via `subprocess` and reusing an existing cached WAV.

## Files

- `app/audio.py`
- `tests/test_audio.py`

## Checklist

- [x] Implement `cache_key` as a SHA-256 of `text|voice|engine`
- [x] Implement `cache_path(cache_dir, text, voice, engine)` returning `<cache_dir>/audio/<key>.wav`
- [x] Implement `synthesize(...)` running `piper --model ... --output_file ...` when the file is missing
- [x] Return `None` when the `piper` binary or voice model is unavailable
- [x] Write the unit tests listed under Tests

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

- Items 1-4: added `cache_key`, `cache_path`, and `synthesize` in `app/audio.py`: SHA-256 of `text|voice|engine`, `<cache_dir>/audio/<key>.wav`, reuse of an existing WAV, `piper --model ... --output_file ...` on a miss with a temp file renamed into place, and `None` when `piper` or the voice model is unavailable.
- Item 5: added `tests/test_audio.py` covering all listed cases (subprocess and `shutil.which` mocked).
- Checks: `uv run pytest` → 55 passed; `ruff check .` → clean; `ruff format --check .` → clean; `pyright .` → 0 errors; task command → exit 0.
- Manual Piper check not run: the `piper` binary is not installed in this environment.
