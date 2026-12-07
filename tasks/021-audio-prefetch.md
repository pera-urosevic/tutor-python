# Prefetch audio for the next sentence

## Description

After the cursor moves, start a low-priority background worker that synthesizes (but does not play) audio for the next sentence's words when they are not cached, so playback is instant when the user gets there.

## Files

- `app/main.py`
- `tests/test_main.py`

## Checklist

- [ ] Trigger prefetch on cursor movement without blocking navigation
- [ ] Skip words whose WAV already exists in the cache
- [ ] Use a separate worker group so prefetch does not cancel playback
- [ ] Write the unit tests listed under Tests

## Verification

- Command: `none`
- Expect: `manual`
- Manual: Navigate forward and confirm WAV files for the next sentence appear in the cache directory before pressing Enter.

## Tests

- File: `tests/test_main.py`
- Command: `uv run pytest tests/test_main.py`
- Cases (audio mocked):
  - moving the cursor starts a prefetch worker
  - words whose WAV is already cached are skipped
  - prefetch uses its own worker group and does not cancel playback
  - prefetch errors are swallowed

## Notes

Requires tasks 012 and 019. Prefetch is best-effort: swallow its errors. Run the project checks before completion.
