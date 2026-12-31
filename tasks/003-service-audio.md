# M3: Service + audio [DONE]

## Description

Complete and verify the M3 vertical slice: background story generation and glossing lifecycle, upload validation, sequential `tts` synthesis, and audio storage/caching with mocked audio and LLM tests.

## Files

- `backend/web/service.py`
- `backend/audio.py`
- `backend/db.py`
- `tests/test_audio.py`
- `tests/web/test_story_flow.py`
- `tests/web/test_story_upload.py`
- `tests/web/test_story_page.py`

## Checklist

- [x] Verify generation starts only on explicit request and follows idle/running/ready/error states
- [x] Verify background glossing uses the in-run cache keyed by `(context_hash, normalized token)`
- [x] Verify upload rejection rules: non-`.txt`/invalid UTF-8/empty → 400; >32 KiB or >100 distinct unresolved tokens → 413
- [x] Verify mock `tts` synthesis runs sequentially, failures are skipped non-blockingly, and audio bytes are stored/reused correctly
- [x] Add/complete M3 tests and fix any failures

## Verification

- Command: `uv run pytest tests/test_audio.py tests/web/test_story_flow.py tests/web/test_story_upload.py tests/web/test_story_page.py && uv run ruff check . && uv run pyright .`
- Expect: `exit 0`
- Manual: `none`

## Notes

No network calls in tests. Do not hold SQLite write transactions open across LLM or TTS calls. No automatic story generation on idle and no type suppressions.

- Item 1: Added `tests/web/test_story_flow.py` lifecycle tests covering idle start with no implicit generation, explicit start, busy rejection, running/ready/error transitions, restart after error, and generated story persistence; `uv run pytest tests/web/test_story_flow.py` → 2 passed (ruff/pyright clean).
- Item 2: Added background `start_glossing` test with duplicate normalized tokens verifying one mocked lookup call via `(context_hash, normalized token)` in-run cache and persisted gloss pronunciation; `uv run pytest tests/web/test_story_flow.py` → 3 passed (ruff/pyright clean).
- Item 3: Added `tests/web/test_story_upload.py` covering UTF-8 BOM acceptance, max-size boundary, 400/413 rejection rules, title/sentence building, distinct unresolved token counting, and API upload rejection/limit acceptance with mocked background start; `uv run pytest tests/web/test_story_upload.py` → 11 passed (ruff/pyright clean).
- Item 4: Added `tests/test_audio.py` for mocked `tts` command/bytes, nonzero/missing/timeout/OSError/missing-output failures; added sequential `tts` ordering, mid-sequence failure skip, stored audio verification, and audio replace/reuse tests in `tests/web/test_story_flow.py`; `uv run pytest tests/web/test_story_flow.py tests/test_audio.py` → 11 passed (ruff/pyright clean).
- Item 5: Added `tests/web/test_story_page.py` for idle and saved-story `/api/story` state; formatted `tests/web/test_story_flow.py`; `uv run pytest && uv run ruff check . && uv run ruff format --check . && uv run pyright .` → exit 0 (105 passed, 0 errors).
