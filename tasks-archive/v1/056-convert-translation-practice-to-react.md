# Convert translation practice to React [DONE]

## Description

Add the translation practice section below the reader on `/react`: the textarea and Check button posting to `/api/translation/check`, previous feedback cleared immediately on submit, the verdict and corrections rendered below, and the loading state at the panel's existing height. Feedback is not persisted and resets whenever the displayed story changes.

## Files

- `frontend/src/api.ts`
- `frontend/src/components/TranslationPractice.tsx`
- `frontend/src/components/TranslationPractice.test.tsx`
- `frontend/src/App.tsx`
- `app/web/static/style.css`

## Checklist

- [x] Render the section only for a ready story, preserving the `translation-practice`/`translation-form` markup: textarea `#translation-input` with `rows={6}`, `dir="auto"`, and placeholder `Type your translation here…`, plus the Check submit button (check: mocked ready state renders the form; generating and error states do not)
- [x] Clear previous feedback immediately on submit and post `{translation, story_id}` to `/api/translation/check` via `api.ts`, keeping the typed text in the textarea (check: resubmitting removes the old verdict while the mocked request is still pending)
- [x] Render an `error` response as `.translation-error` with `role="alert"` and a `feedback` response as the verdict heading (`dir="auto"`) followed by the `Corrections` list with `correction-original`, `correction-corrected`, and `correction-explanation` classes, mirroring `translation_feedback.html` (check: empty-translation error and a two-correction verdict render with the same classes and texts)
- [x] Add `.translation-feedback.loading` rules next to the `.translation-feedback.htmx-request` rules in `style.css` with identical declarations (dimmed panel plus `Checking…` line) and apply the `loading` class while the request is pending (check: delayed mocked fetch shows "Checking…", then the result)
- [x] Disable Check while its request is pending or a story is generating, under the shared page lock from tasks 054-055, and reset feedback whenever `selected_story_id` changes (check: switching stories clears the verdict and re-enables Check when idle)

## Verification

- Command: `pnpm -C frontend test && pnpm -C frontend run typecheck && pnpm -C frontend run build && uv run pytest tests/web/test_react_shell.py -q`
- Expect: `exit 0`
- Manual: run `uv run tutor`, open `http://127.0.0.1:33733/react`, check an empty translation, a real translation, and a second check after editing; the previous feedback must clear instantly on submit, and switching stories in the picker must clear it too.

## Notes

- Always post to the API, including for an empty textarea; the server returns `Type a translation first.` — do not add a client-side validation shortcut.
- Keep the textarea controlled by component state so its content survives both submitting and story switches within the same story; only the feedback resets on a story change.
- Keep exact texts and classes from `story_body.html` and `translation_feedback.html`. There is no hidden `story_id` input in React; the id comes from story-state.
- The text-entry keyboard guard from task 053 now has a real textarea to protect: arrow keys typed in the textarea must not move the word selection (covered by the `App` tests passing with this component mounted).
- Do not touch the HTMX page, templates, `app.js`, or Python code. The `.htmx-request` CSS rules stay until task 057.
- Depends on tasks 050, 053, and 055.
- Applied: added `TranslationPractice.tsx` and its tests, `checkTranslation` plus response types in `api.ts`, mounted the section in `App.tsx` for ready stories, and added `.translation-feedback.loading` rules in `style.css`. Verified with `vitest run` (31 passed), `tsc --noEmit`, `vite build`, and `uv run pytest tests/web/test_react_shell.py -q` (3 passed); `pnpm` is broken in this environment, so the equivalent local binaries were used.
