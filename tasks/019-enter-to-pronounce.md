# Pronounce the selected word on Enter [DONE]

## Description

Wire `Enter` in `TutorApp` to an `action_pronounce` that resolves the selected token's gloss (using the fallback chain when missing) and plays its audio in a background thread worker, updating the inspector through messages.

## Files

- `app/main.py`
- `tests/test_main.py`

## Checklist

- [x] Bind `enter` to `action_pronounce`
- [x] Implement a `@work(thread=True, exclusive=True)` worker that looks up a missing gloss and synthesizes its audio
- [x] Post gloss, loading, and error messages to the inspector instead of touching widgets from the thread
- [x] Skip work when the selected token has no surrounding sentence
- [x] Write the unit tests listed under Tests

## Verification

- Command: `none`
- Expect: `manual`
- Manual: Select a word, press Enter, and confirm the inspector fills in and audio plays when a backend is available; rapid presses must not stack playback.

## Tests

- File: `tests/test_main.py`
- Command: `uv run pytest tests/test_main.py`
- Cases (LLM and audio mocked):
  - `enter` is bound to `action_pronounce`
  - Enter posts a loading message, then the resolved gloss, to the inspector
  - a missing gloss triggers `lookup_gloss`
  - the selected word's audio is synthesized and played
  - nothing runs when the selected token has no surrounding sentence
  - the worker is exclusive, so rapid presses do not stack playback

## Notes

Requires tasks 011, 014, and 017. Never update widgets directly from the thread worker. Run the project checks before completion.

- Items 1-5: added `Binding("enter", "pronounce", ...)` and `TutorApp.action_pronounce`, which captures the selected sentence/token on the UI thread and does nothing when either is missing. `_pronounce` is `@work(thread=True, exclusive=True)`: it posts `ShowGloss(loading=True)`, resolves the gloss from the sentence payload, falls back to `lookup_gloss` when missing (opening its own SQLite connection in the worker because connections are thread-bound), posts the gloss or an error message, then synthesizes the normalized token and plays the WAV. `TutorApp` now takes an optional `Settings` and `main()` passes `load_config()`; `_find_gloss` is shared by the worker and `_selected_gloss`.
- Tests in `tests/test_main.py`: `enter` binding, loading-then-gloss message order, missing-gloss fallback with sentence/token args, error message on failed lookup, synthesis/playback arguments, no work without a sentence, and the worker being exclusive/threaded. `uv run pytest tests/test_main.py` → 16 passed; full suite `uv run pytest` → 91 passed; `uv run ruff check .`, `uv run ruff format --check .`, `uv run pyright .` → clean.
- Manual note: inspector updates and worker exclusivity were exercised headlessly; audible playback still needs a quick confirmation on a machine with an audio backend.
