# Prefetch audio for the next sentence [DONE]

## Description

After the cursor moves, start a low-priority background worker that synthesizes (but does not play) audio for the next sentence's words when they are not cached, so playback is instant when the user gets there.

## Files

- `app/main.py`
- `tests/test_main.py`

## Checklist

- [x] Trigger prefetch on cursor movement without blocking navigation
- [x] Skip words whose WAV already exists in the cache
- [x] Use a separate worker group so prefetch does not cancel playback
- [x] Write the unit tests listed under Tests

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

- Added `_prefetch_next_sentence` / `_prefetch` to `app/main.py`: cursor moves schedule a thread worker in group `prefetch` that synthesizes uncached words of the next sentence (`contextlib.suppress(Exception)` keeps it best-effort).
- Added 4 tests to `tests/test_main.py` (worker start, cached words skipped, separate worker group, errors swallowed).
- `uv run pytest tests/test_main.py` → 24 passed; `uv run ruff check .`, `uv run ruff format --check .`, `uv run pyright .` → clean.
- Manual cache check (navigate forward, see WAVs appear) was not run in this environment.
