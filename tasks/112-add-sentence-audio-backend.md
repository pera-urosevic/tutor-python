# Add sentence audio backend

## Description

Synthesize one `.ogg` per story sentence when a story is generated or uploaded, store the bytes in a new SQLite `audio` table keyed by `(story_id, sentence_index)`, serve them through `GET /api/audio`, include an `audio_url` in `SelectResponse` when audio exists, and delete a story's audio rows when the story is deleted. Audio is generated only during story creation; missing audio is never synthesized lazily afterwards.

## Files

- `backend/audio.py` (new)
- `backend/db.py`
- `backend/web/service.py`
- `backend/web/api.py`
- `tests/test_audio.py` (new)
- `tests/test_db.py`
- `tests/web/test_audio.py` (new)
- `tests/web/test_selection.py`
- `tests/web/test_story_flow.py`
- `tests/web/test_story_upload.py`
- `PLAN.md`
- `README.md`

## Checklist

- [x] Add `backend/audio.py` with a helper that runs `tts --write <unique temp .ogg> <text> <lang> <voice>` via `subprocess.run` from PATH with a 30-second timeout, reads the written `.ogg` bytes, always cleans up the temp file, and logs returns `None` on missing binary, non-zero exit, timeout, or missing output (check: `tests/test_audio.py` covers the exact argv, timeout, cleanup, and each failure mode with a mocked `subprocess.run`)
- [x] Bump `SCHEMA_VERSION` to 4 with an `audio (story_id INTEGER NOT NULL, sentence_index INTEGER NOT NULL, ogg BLOB NOT NULL, PRIMARY KEY (story_id, sentence_index))` table and per-version migration; add `put_audio`, `get_audio`, have `save_story` return the new story id, and make `delete_story` delete that story's audio rows (check: `tests/test_db.py` covers migration from v3, round-trip, missing rows, replacing, delete cleanup, and logged errors)
- [x] Generate and store audio for every sentence in both `StoryGenerator._generate` and `StoryGenerator._gloss` after glossing and before the generator marks the story ready, using the active profile's `target_lang` and `voice`; a failed sentence is skipped with an error logged and does not fail the story (check: `tests/web/test_story_flow.py` and `tests/web/test_story_upload.py` mock the synthesizer and assert stored audio for each sentence plus the failure path)
- [x] Add `GET /api/audio` requiring `story_id` and `sentence` query params: return 404 when the story, sentence index, or audio row is missing, and otherwise return `audio/ogg` with `Cache-Control: public, max-age=31536000, immutable`; add nullable `audio_url` = `/api/audio?story_id=<id>&sentence=<index>` to `SelectResponse`, set it only when an audio row exists for the resolved story/sentence (check: `tests/web/test_audio.py` and `tests/web/test_selection.py` cover 200 headers/body, 404 cases, and `audio_url` present vs null)
- [x] Update the audio/storage sections of `PLAN.md` and `README.md` to describe per-sentence generation at story creation, the `audio` table, `GET /api/audio`, and no lazy synthesis (check: both documents mention the `tts --write` command and the 404 behavior)
- [x] Run the checks (check: `uv run pytest && uv run ruff check . && uv run ruff format --check . && uv run pyright .` all exit 0)

## Verification

- Command: `uv run pytest && uv run ruff check . && uv run ruff format --check . && uv run pyright .`
- Expect: `exit 0`
- Manual: with `tts` on PATH, generate a story and request `GET /api/audio?story_id=<id>&sentence=0`, confirming `Content-Type: audio/ogg`, the immutable cache header, and audible playback when the bytes are opened; deleting the story makes the same request return 404.

## Notes

- `tts` usage on this machine: `tts --write <file.ogg> <text> <lang> <voice>` where `<lang>` is the profile's `target_lang` and `<voice>` is the profile's `voice` from task 111.
- Do not store lang or voice in the audio table, do not share audio across stories, and do not synthesize on demand in `GET /api/audio`; if audio was not generated during story creation it stays unavailable.
- Do not fail story generation/upload when `tts` fails; log the error and leave that sentence without a row.
- Reuse the existing API patterns: `Database` errors are logged, mutations stay on `POST`, and query-param validation returns 404 for unknown story/sentence/audio.
- The frontend does not consume `audio_url` yet; that is task 113. Adding the field must not break the existing frontend strict parser (it ignores unknown keys).
- Update existing backend test fixtures that assert the exact `SelectResponse` shape or schema version.
- Do not edit completed task files in `tasks/`; they are history.
- Item 1: added `backend/audio.py` with `synthesize_sentence(text, lang, voice)` (30s timeout, temp `.ogg` cleanup, logs and returns `None` on failures) and `tests/test_audio.py`; `uv run pytest tests/test_audio.py` passed (6 passed).
- Item 2: bumped `SCHEMA_VERSION` to 4 with the `audio` table migration, `put_audio`/`get_audio`, `save_story` returning the id, and `delete_story` removing audio rows; `uv run pytest tests/test_db.py` passed (53 passed).
- Item 3: synthesized and stored per-sentence audio after glossing in `_generate` and `_gloss`, skipping/logging failed sentences; also mocked the synthesizer in `tests/web/conftest.py` so unrelated web tests do not invoke real `tts`; targeted story flow/upload tests passed.
- Item 4: added `GET /api/audio` with immutable caching and 404 cases, plus nullable `SelectResponse.audio_url` only when an audio row exists; `uv run pytest tests/web/test_audio.py tests/web/test_selection.py` passed.
- Item 5: documented per-sentence audio creation, the `audio` table, `tts --write`, `GET /api/audio`, 404 behavior, and no lazy synthesis in `PLAN.md` and `README.md`; docs inspected manually.
- Item 6: full verification command passed: 301 backend tests, ruff check/format, and pyright all exited 0.
