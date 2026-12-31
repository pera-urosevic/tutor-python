# Make GET /api/story read-only and add host/origin checks [DONE]

## Description

A GET request can start a story generation, which violates HTTP semantics and lets every poll against an empty database create a thread. Any web page can trigger it with `<img src="http://127.0.0.1:33733/api/story">`, the multipart upload endpoint accepts cross-site form posts, and no host allowlist is configured. Start generation only from POST, keep GET for reading, and add Host and Origin checks for mutations.

## Files

- `backend/web/api.py`
- `backend/web/app.py` (`uvicorn.run`)
- `frontend/src` (polling and mutation calls that rely on the current behavior)
- `tests/web/test_api_read.py`
- `tests/web/test_app.py`

## Checklist

- [x] Remove generation side effects from `GET /api/story` (check: a GET against an empty database creates no thread)
- [x] Expose an explicit POST path for starting generation and update the frontend (check: the frontend still gets a story after the POST)
- [x] Add an allowed Host list and reject mutations with a foreign Origin (check: tests cover allowed and rejected requests)
- [x] Run the web API and app tests (check: `uv run pytest tests/web/test_api_read.py tests/web/test_app.py` exits 0)

## Verification

- Command: `uv run pytest tests/web/test_api_read.py tests/web/test_app.py && uv run ruff check . && uv run ruff format --check . && uv run pyright .`
- Expect: `exit 0`
- Manual: `none`

## Notes

- The API is local-only; allow `127.0.0.1`, `localhost`, and the configured port, and keep dev origins working.
- Only the user may add `# type: ignore` or similar comments.
- `GET /api/story` no longer starts generation. `useStoryState` starts one with `POST /api/story/regenerate` when the initial state is idle and empty, and re-reads the story when that POST conflicts with another client.
- `create_server_app` wraps the FastAPI app in `TrustedHostMiddleware` with `ALLOWED_HOSTS = ("127.0.0.1", "localhost")`; `main` serves that wrapper, so the test client stays usable with its default host.
- Mutations are guarded by the `verify_mutation_origin` router dependency: an `Origin` header must be a loopback `http`/`https` origin (the app or a Vite dev server); requests without `Origin` are unaffected.
- Updated tests outside the task's `## Files` list: `tests/web/test_story_flow.py` (four tests now start generation with POST) and `tests/test_config.py` (main serves the wrapped app).
- `uv run pytest tests/web/test_api_read.py tests/web/test_app.py && uv run ruff check . && uv run ruff format --check . && uv run pyright .` → exit 0 (32 passed; ruff, format and pyright clean). Full suite: 179 passed. Frontend: 77 passed, `tsc --noEmit` and ESLint clean.
