# Harden upload handling [DONE]

## Description

The 10 KB upload cap is checked only after Starlette has parsed the whole multipart body into memory, and one error text covers wrong extension, too large, invalid UTF-8, and empty file. A UTF-8 BOM is kept and becomes part of the first token, and 10 KB is quite small for a story. Enforce a transport-level limit, read in chunks, distinguish the error cases, decode with `utf-8-sig`, and reconsider the cap.

## Files

- `backend/web/api.py` (`read_uploaded_text`)
- `tests/web/test_story_upload.py`

## Checklist

- [x] Enforce the size limit while reading rather than after parsing (check: an oversized upload is rejected with a distinct 413 error)
- [x] Return distinct errors for wrong extension, too large, invalid UTF-8, and empty file (check: one test per case)
- [x] Decode with `utf-8-sig` so a BOM is not part of the first token (check: an upload with a BOM yields a clean first word)
- [x] Reconsider and document the cap (check: the chosen value is covered by tests)

## Verification

- Command: `uv run pytest tests/web/test_story_upload.py && uv run ruff check . && uv run ruff format --check . && uv run pyright .`
- Expect: `exit 0`
- Manual: `none`

## Notes

- `read_uploaded_text` now reads in 1 KiB chunks and raises `413` (`UPLOAD_TOO_LARGE_ERROR_TEXT`) as soon as `MAX_UPLOAD_SIZE_BYTES` is exceeded; wrong extension, invalid UTF-8 and empty files return distinct `upload_error` texts on the existing 200 response.
- Cap raised to 32 KiB: it stays under the 64 KiB transport limit from task 083, and `MAX_NEW_WORDS` (task 076) remains the cost bound.
- Updated `tests/web/test_api_mutations.py` outside this task's `## Files` list: the upload tests asserted the old 10 KB cap and the single generic error text.
- `uv run pytest tests/web/test_story_upload.py tests/web/test_api_mutations.py && uv run ruff check . && uv run ruff format --check . && uv run pyright .` → exit 0.
- Keep the upload cap consistent with the per-story word cap from task 076.
- Only the user may add `# type: ignore` or similar comments.
