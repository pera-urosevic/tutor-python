# Convert story header actions to React [DONE]

## Description

Add the masthead to `/react` with the tagline, language pair, "New story" topic form, "Upload story" file form, and the saved-story picker with its Remove button, calling the task 051 mutation endpoints and replacing page state with each response. While any request is in flight or a story is generating, every button on the page is disabled, porting task 049.

## Files

- `frontend/src/api.ts`
- `frontend/src/components/StoryHeader.tsx`
- `frontend/src/components/StoryHeader.test.tsx`
- `frontend/src/App.tsx`

## Checklist

- [x] Render the masthead with the exact tagline and `<target> ⇒ <native>` languages from the story-state, using the story's languages when a story is present (check: mocked state renders both names)
- [x] Submit the new-story form (`#story-topic` input, placeholder `Describe a topic…`, Enter submits) via `POST /api/story/regenerate` with `{topic}`, then apply the returned generating state (check: submitting posts the typed topic and shows "Generating story...")
- [x] Submit the upload form (`#story-file` input with `accept=".txt,text/plain"`) as multipart `FormData` to `/api/story/upload`, and render `upload_error` in the two placements `story_body.html` uses: standalone `.story-upload-error` alert when there is no story, inline `.upload-error` paragraph when there is one (check: mocked error state renders the alert in the right place with `role="alert"`)
- [x] Render the story picker only when stories exist: options as `<title> · <created_at with T replaced by a space, first 16 chars>`, a disabled selected placeholder option when `selected_story_id` is null, change events fetching `GET /api/story?story_id=<id>` (check: changing the select requests that story and preselects it)
- [x] Gate Remove behind `window.confirm("Remove this story?")`, disable it when no story is selected, and on confirmation post `{story_id}` to `/api/story/delete` and apply the returned state (check: cancelling the confirm sends nothing; confirming deletes and shows the newest remaining story or the generating state)
- [x] Disable every button while any mutation is pending or the state is `generating`, restoring each button's own logic afterwards — notably Remove stays disabled with no selection — while leaving inputs, the picker select, and word spans enabled, per task 049 (check: buttons disable during a mocked pending upload and Remove remains disabled afterwards when nothing is selected)

## Verification

- Command: `pnpm -C frontend test && pnpm -C frontend run typecheck && pnpm -C frontend run build && uv run pytest tests/web/test_react_shell.py -q`
- Expect: `exit 0`
- Manual: run `uv run tutor`, open `http://127.0.0.1:33733/react`, and exercise New story (empty and with a topic), Upload story (valid `.txt` and a `.md` file), the picker switching between saved stories, and Remove confirmed and cancelled; every button must disable during each request and generation, and the picker must stay in sync after each action.

## Notes

- Each mutation response replaces the whole story-state, which also resets the word selection, inspector, and (from task 056) translation feedback — the React equivalent of the HTMX `#story` swap plus the out-of-band picker update. Do not preserve selection or feedback across a story change.
- Send the upload with `fetch` and a `FormData` body without setting `Content-Type` manually, so the browser adds the multipart boundary; the field name must remain `story_file`.
- Keep the exact texts, placeholders, classes, and ids from `index.html` and the partials (`story-topic`, `story-file`, `new-story`, `upload-story`, `story-select`, `remove-story`, `story-picker`).
- The languages line uses the API's top-level settings languages before a story exists; this only fills the header that HTMX renders blank during generation.
- pending/generating button disabling is shared page state in `App` (a pending counter plus the story-state), passed to `StoryHeader` and the retry button from task 054; do not implement a second local lock in the header.
- Do not touch the HTMX page, templates, `app.js`, CSS, or Python code.
- Depends on tasks 050, 051, 052, and 054.
- `frontend/src/components/StoryHeader.tsx`: renders the `.masthead` with the exact tagline and `<target> ⇒ <native>` languages, using the story's languages when a story is present and the story-state's top-level languages otherwise; App renders the header above `#story` in every loaded state (ready, generating, and error).
- `frontend/src/api.ts`/`frontend/src/components/StoryHeader.tsx`: the new-story form (`.new-story-form`, `#story-topic` with placeholder `Describe a topic…`) submits its typed topic via `regenerateStory(topic)` posting `{topic}` to `/api/story/regenerate` (`regenerateStory()` with no topic still posts `{}`, keeping the task 054 retry contract), and App applies the returned generating state.
- `frontend/src/api.ts`/`frontend/src/components/StoryHeader.tsx`/`frontend/src/App.tsx`: the upload form (`.upload-story-form`, `#story-file` with `accept=".txt,text/plain"`) reads the chosen file and posts it as multipart `FormData` (field `story_file`, no manual `Content-Type`) via `uploadStory()` to `/api/story/upload`; App renders `upload_error` in `story_body.html`'s branch order — standalone `.story-upload-error` (`role="alert"`, `.upload-error-text`) when there is no story, ahead of the generating/error branches, and inline `.upload-error` (`role="alert"`) before the title when there is one.
- `frontend/src/api.ts`/`frontend/src/components/StoryHeader.tsx`: the picker renders only when stories exist (`.story-picker` with `.story-select`/`aria-label="Saved stories"`), options formatted as `<title> · <created_at[:16] with T replaced by a space>`, a disabled placeholder option (selected via the select's `value=""` when `selected_story_id` is null), and change events fetching `GET /api/story?story_id=<id>` via `fetchStory(storyId)` whose returned state preselects the chosen story.
- `frontend/src/api.ts`/`frontend/src/components/StoryHeader.tsx`: Remove (`.remove-story`) is disabled when no story is selected or buttons are locked, gates on `window.confirm("Remove this story?")` (cancelling sends nothing), and on confirmation posts `{story_id}` via `deleteStory()` to `/api/story/delete`, applying the returned newest-remaining or generating state.
- `frontend/src/App.tsx`: a `pendingCount` counter plus the story-state gives `buttonsDisabled`, passed to `StoryHeader` and the retry button (replacing task 054's `isRegenerating`), so every button disables while any header mutation (new, upload, picker fetch, delete, retry) is pending or the state is `generating` and each button's own logic is restored afterwards (Remove stays disabled with no selection); inputs, the picker select, and word spans stay enabled. All mutations run through one sequence-guarded runner in App that applies the response via `applyStoryState` (resetting selection/inspector) and decrements the counter in `finally`.
- `frontend/src/components/StoryHeader.test.tsx`: added 10 tests covering the tagline and story/top-level languages, no picker without stories, the typed-topic regenerate post showing "Generating story...", the multipart upload (`story_file` field, no manual `Content-Type`), both `upload_error` placements with `role="alert"`, picker option formatting/placeholder/preselect, Remove cancel and confirm, and the pending-upload button lock with Remove staying disabled afterwards; `pnpm -C frontend test && pnpm -C frontend run typecheck && pnpm -C frontend run build && uv run pytest tests/web/test_react_shell.py -q` → exit 0 (26 frontend tests, 3 shell tests; the `pnpm` shim on PATH is broken here, so the Homebrew pnpm was put first on PATH), and `uv run pytest -q && uv run ruff check . && uv run ruff format --check . && uv run pyright .` → 188 passed, all checks passed. Manual browser check at `/react` was not run: headless environment with no browser available; the header flows are covered by the jsdom tests.
