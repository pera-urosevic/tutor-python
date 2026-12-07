# Play pronunciation audio in the browser [DONE]

## Description

Serve synthesized speech as WAV and play it in the browser. The server keeps using Piper and the existing audio cache, but `sounddevice`/`mpv` playback is no longer used by the web UI.

## Files

- `app/web/app.py`
- `app/web/service.py`
- `app/web/static/app.js`
- `app/web/templates/index.html`
- `tests/web/test_audio.py`

## Checklist

- [x] Add `GET /audio` accepting `text` (word or sentence), synthesize through `app.audio.synthesize` with the configured model, voice, and cache, and return the WAV with `FileResponse` (check: mocked synthesize returns a temp WAV and the response is `audio/wav`)
- [x] Return a clear error response when synthesis is unavailable or fails instead of raising (check: mocked failure returns the message)
- [x] Reuse the cached file when present without invoking Piper again (check: `synthesize` mock is not called)
- [x] Play the returned URL with a hidden `<audio>` element in `app.js` when the user presses `Enter` on a word or `s` for the sentence (check: served script contains the audio logic)
- [x] Write tests for cache hit, synthesis miss, and failure (check: `uv run pytest tests/web/test_audio.py -q` exits 0)

## Verification

- Command: `uv run pytest tests/web/test_audio.py -q`
- Expect: `exit 0`
- Manual: press `Enter` on a word with Piper installed and hear it in the browser.

## Tests

- File: `tests/web/test_audio.py`
- Command: `uv run pytest tests/web/test_audio.py -q`
- Cases:
  - a cached WAV is served without calling `synthesize`
  - a cache miss calls `synthesize` once and serves the new file
  - a synthesis failure returns an error response with a message
  - an empty `text` parameter returns 400

## Notes

Do not remove `app/audio.py`; its synthesis and cache helpers remain. Validate the `text` parameter and keep using `cache_path` for the filename. sounddevice/mpv playback is server-side and not part of this endpoint. Before completion run `uv run ruff check .`, `uv run ruff format --check .`, and `uv run pyright .`.

- Added `audio_path()` and `AUDIO_ERROR_TEXT` in `app/web/service.py`; cache hit returns before `synthesize`, failure/unavailable returns `None`.
- Added `GET /audio` in `app/web/app.py`: empty/whitespace `text` → 400, `FileResponse(media_type="audio/wav")`, 503 with `AUDIO_ERROR_TEXT` on failure.
- Added hidden `<audio id="pronunciation">` to `index.html` and Enter/`s` playback in `app.js` via `/audio?text=...`.
- Added `tests/web/test_audio.py` plus `tests/__init__.py` and `tests/web/__init__.py` (needed because `test_audio` basenames collided during full-suite collection).
- `uv run pytest tests/web/test_audio.py -q` → 8 passed; `uv run pytest -q` → 156 passed; ruff check/format and pyright → clean.
- Manual browser playback check (Piper installed) still needs user confirmation.
