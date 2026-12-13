# Add React story polling and retry [DONE]

## Description

Handle the non-ready story states on `/react` as the HTMX `story_body.html` does: show "Generating story..." while generation runs and poll `GET /api/story` every 2 seconds until the story is ready or an error appears, and show the error state with a "Try again" button that posts to `/api/story/regenerate`. Header actions and translation practice are not on this page yet (tasks 055-056).

## Files

- `frontend/src/api.ts`
- `frontend/src/App.tsx`
- `frontend/src/App.test.tsx`

## Checklist

- [x] Render the generating state with the existing `generating`/`generating-text` classes and exact text `Generating story...` when the story-state is `generating`, with no reader or inspector (check: mocked generating state renders the text and no word spans)
- [x] Poll `GET /api/story` every 2000 ms while the state is `generating`, replacing page state with each response and stopping the interval as soon as the state is no longer `generating`, including on unmount (check: fake-timer test advances through generating to ready and confirms no further fetches after ready)
- [x] Render the error state with `story-error`/`story-error-text` classes, exact text `Could not generate a story.`, and a `story-retry` "Try again" button (check: mocked error state renders the button)
- [x] Post `{}` to `/api/story/regenerate` from `api.ts` when "Try again" is clicked, replace page state with the response, and resume polling from the generating state (check: clicking the button posts once and the returned generating state restarts the poll)
- [x] Disable the retry button while a regenerate request is in flight or the state is `generating`, porting the task 049 button lock to this page (check: button is disabled during the mocked pending request and the following generating window)

## Verification

- Command: `pnpm -C frontend test && pnpm -C frontend run typecheck && pnpm -C frontend run build && uv run pytest tests/web/test_react_shell.py -q`
- Expect: `exit 0`
- Manual: run `uv run tutor` against an empty database at `http://127.0.0.1:33733/react`; the generating text must stay until the story appears without a page reload, and with the model server stopped the error state must appear with an enabled "Try again" button.

## Notes

- Use a single interval driven by the current story-state (effect keyed on `state === "generating"`), cleaned up on unmount or when leaving the generating state; do not stack intervals across re-renders.
- Ignore poll responses that arrive after a mutation response has been applied (request-sequence guard, as in task 053) so a slow poll cannot resurrect the generating view over the ready story.
- When polling transitions to a ready story, reset the word selection and inspector to idle, mirroring the HTMX swap that replaces the whole `#story` body.
- Keep global button-disabling beyond the retry button out of this task; the header buttons arrive in task 055 and must then honor the same pending/generating lock.
- Do not touch the HTMX page, templates, `app.js`, CSS, or Python code.
- Depends on tasks 050, 051, and 053.
- `frontend/src/App.tsx`: renders the generating state (`.generating`/`.generating-text`, exact `Generating story...`, no reader or inspector) when the story-state is `generating`, ahead of any story payload, mirroring the HTMX partial's branch order.
- `frontend/src/App.tsx`: a single interval keyed on `state === "generating"` polls `GET /api/story` every 2000 ms, is cleaned up on unmount or when leaving the generating state, and a shared request-sequence guard (also used by the initial fetch and the regenerate mutation) ignores stale poll responses; applying a polled/mutated state resets the word selection and inspector to idle.
- `frontend/src/App.tsx`: renders the error state (`.story-error` with `role="alert"`, `.story-error-text`, exact `Could not generate a story.`) with a `.story-retry` "Try again" button.
- `frontend/src/api.ts`/`frontend/src/App.tsx`: added `regenerateStory()` posting `{}` to `/api/story/regenerate`; clicking "Try again" applies the returned generating state, which resumes polling, and a failed request keeps the error state with the button re-enabled.
- `frontend/src/App.tsx`: the retry button is disabled while a regenerate request is in flight (`isRegenerating`) or the state is `generating` (`isGenerating`); during the generating window the button is unmounted with the error view, and it is enabled again if polling returns to the error state.
- `frontend/src/App.test.tsx`: added 7 tests covering the generating view with no word spans, fake-timer polling at exactly 2000 ms through to ready with no further fetches and an idle inspector, polling stopped on unmount, a stale poll response ignored after a newer poll applied ready, the error view, the `{}` regenerate post resuming polling, and the pending/generating retry lock; `pnpm -C frontend test && pnpm -C frontend run typecheck && pnpm -C frontend run build && uv run pytest tests/web/test_react_shell.py -q` → exit 0 (16 frontend tests, 3 shell tests; build regenerated `app/web/static/react/`), and `uv run pytest -q && uv run ruff check . && uv run ruff format --check . && uv run pyright .` → 188 passed, all checks passed. Manual browser check at `/react` was not run: headless environment with no browser available; the generating/error/retry flows are covered by the fake-timer jsdom tests.
