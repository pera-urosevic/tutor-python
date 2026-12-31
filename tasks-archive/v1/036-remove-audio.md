# Remove the audio feature [DONE]

## Description

Remove every audio-related capability from the app: Piper TTS synthesis and its WAV cache, the `GET /audio` endpoint, browser playback, the sounddevice/mpv helpers, the SQLite audio cache, the audio configuration keys, the audio dependencies, the audio tests, and the audio sections of the docs. The app keeps text story generation, reading, and gloss lookup only.

## Files

- `app/audio.py` (delete)
- `app/web/app.py`
- `app/web/service.py`
- `app/web/static/app.js`
- `app/web/templates/index.html`
- `app/db.py`
- `app/config.py`
- `pyproject.toml`
- `codebook.toml`
- `tests/test_audio.py` (delete)
- `tests/web/test_audio.py` (delete)
- `tests/test_db.py`
- `tests/test_config.py`
- `tests/web/conftest.py`
- `tests/web/test_story_flow.py`
- `tests/web/test_gloss_lookup.py`
- `tests/web/test_selection.py`
- `tests/web/test_story_page.py`
- `PLAN.md`
- `README.md`

## Checklist

- [x] Delete `app/audio.py`, `tests/test_audio.py`, and `tests/web/test_audio.py`
- [x] Remove the `/audio` route and the `audio_path`/`AUDIO_ERROR_TEXT` helpers from `app/web/`, and remove `playPronunciation` plus the hidden `<audio>` element from `app.js`/`index.html`
- [x] Drop the `audio` table and the `put_audio`/`get_audio_path` methods from `app/db.py`, updating `tests/test_db.py` (expected table set, audio tests, and the error-count tests)
- [x] Remove `piper_model`, `piper_voice`, and `cache_dir` from `Settings`/`load_config`, and update every test that constructs `Settings(cache_dir=...)` or asserts those fields
- [x] Remove `sounddevice` and `numpy` from `pyproject.toml`, drop `sounddevice` from `codebook.toml`, and refresh the environment with `uv sync`
- [x] Rewrite the audio sections of `PLAN.md` and `README.md` (pipeline, endpoint, cache, config keys, module layout, dependencies, interaction notes)

## Verification

- Command: `uv run pytest && uv run ruff check . && uv run ruff format --check . && uv run pyright .`
- Expect: `exit 0`
- Manual: `grep -rniE "audio|piper|sounddevice|mpv" app tests pyproject.toml README.md PLAN.md` prints nothing

## Notes

- Keep the `pronunciation` field on `WordGloss` and its inspector display: it is gloss text, not audio playback.
- Do not repurpose the `Enter`/`s` keys to new behavior; just remove their audio handling (and the now-unused `sentenceText` helper).
- Do not edit completed task files in `tasks/`; they are history.
- Existing SQLite files keep a stale `audio` table because the schema version stays at 1. Do not add a migration unless asked.
- `uv.lock` and `.venv` must be refreshed with `uv sync` so `sounddevice`/`numpy` are actually removed.

Applied notes:

- Item 1: deleted `app/audio.py`, `tests/test_audio.py`, and `tests/web/test_audio.py`.
- Item 2: removed the `/audio` route and audio helpers from `app/web/app.py`/`service.py`, and `playPronunciation`, `sentenceText`, the `Enter`/`s` branches, and the hidden `<audio>` element from `app.js`/`index.html`.
- Item 3: dropped the `audio` table and `put_audio`/`get_audio_path` from `app/db.py`; updated `tests/test_db.py` table set, removed the audio tests, and lowered the logged-error counts to 2.
- Item 4: removed `piper_model`, `piper_voice`, and `cache_dir` from `Settings`/`load_config`; updated `tests/test_config.py` and every web test constructing `Settings(cache_dir=...)`.
- Item 5: removed `sounddevice`/`numpy` from `pyproject.toml`, dropped `sounddevice` from `codebook.toml`, and ran `uv sync` (uninstalled 12 packages including sounddevice and numpy).
- Item 6: rewrote the audio sections of `PLAN.md` and `README.md`; also removed the now-stale `Enter`/`s` playback mentions and the Piper link.
- Verification: `uv run pytest && uv run ruff check . && uv run ruff format --check . && uv run pyright .` → exit 0 (86 passed; ruff and pyright clean).
- Manual: `grep -rniE "audio|piper|sounddevice|mpv" app tests pyproject.toml README.md PLAN.md` → no matches (grep exit 1).
