# Convert reader and inspector to React [DONE]

## Description

Replace the placeholder App on `/react` with the story reader and inspector sidebar: sentences rendered as clickable word spans, word selection by mouse and keyboard posting to `/api/select`, and the inspector showing the idle, gloss, error, and loading states exactly as the HTMX page does. Story generation, header actions, and translation practice are not on this page yet (tasks 054-056).

## Files

- `frontend/src/api.ts`
- `frontend/src/components/Reader.tsx`
- `frontend/src/components/Inspector.tsx`
- `frontend/src/App.tsx`
- `frontend/src/App.test.tsx`
- `app/web/static/style.css`

## Checklist

- [x] Render the reader in `Reader.tsx` with the same markup contract as `story_body.html`: `.reader` article with `dir`, `.sentence` paragraphs, and word spans keeping `id="word-<sentence>-<token>"`, `data-sentence`, `data-token`, `data-story`, and the `selected` class on exactly the selected word (check: mocked ready state renders every token and only the clicked word gets `selected`)
- [x] Post selections to `/api/select` from `api.ts` with `{sentence, token, story_id}` (omitting `story_id` when none) and render the response in `Inspector.tsx`: idle text, gloss heading/translation/lemma/pos/pronunciation with lookup links (`target="_blank"`, `rel="noopener noreferrer"`), or the error text with word and sentence links (check: gloss and miss responses render as in `inspector.html`)
- [x] Show the loading state while a lookup is in flight by adding `.inspector.loading` rules next to the `.inspector.htmx-request` rules in `style.css` with identical declarations, and apply the `loading` class in `Inspector.tsx` (check: with a delayed mocked fetch the inspector shows "Looking up…" at its pre-request height, then the gloss)
- [x] Support keyboard selection in `App.tsx`: ArrowRight/`n` and ArrowLeft/`p` move with wrap-around, Escape clears the selection back to idle without a request, and keys are ignored while the target is text entry (input, textarea, select, or contentEditable), mirroring `app.js` (check: dispatched keydown events move/clear the selection and do nothing from an input)
- [x] Ignore stale lookup responses so rapid clicks or key repeats show only the latest word's gloss (check: two overlapping mocked responses resolving out of order leave the second word's gloss displayed)
- [x] Show `Could not look up this word.` in the inspector when the fetch fails or returns non-OK, without lookup links (check: rejected mocked fetch renders the error text)

## Verification

- Command: `pnpm -C frontend test && pnpm -C frontend run typecheck && pnpm -C frontend run build && uv run pytest tests/web/test_react_shell.py -q`
- Expect: `exit 0`
- Manual: run `uv run tutor`, open `http://127.0.0.1:33733/react`, and click words and use the arrow keys, `n`/`p`, and Escape; the selection highlight and inspector must follow the pointer and keyboard, the inspector must keep its height while looking up, and typing in any text field must not move the selection.

## Notes

- Keep the word spans as plain `<span>` elements with click handlers — do not add `tabindex`, roles, or button semantics; accessibility changes are out of scope for the conversion.
- Keep the exact texts and classes from the templates and `service.py` constants (`Select a word`, `Could not look up this word.`, `(no pronunciation)`); lookup links come from the API response, never built client-side from `lookup_url`.
- Do not touch the HTMX page, templates, `app.js`, or Python code. The `.htmx-request` CSS rules stay until task 057 renames them away.
- Selection state lives in `App`; `Reader` and `Inspector` are presentational and receive data/callbacks as props. Types for the select request/response live in `api.ts`.
- Depends on tasks 050 and 052.
- `frontend/src/components/Reader.tsx`: renders the `.reader` article with `dir`, `.sentence` paragraphs, and plain word `<span>`s keeping `id="word-<sentence>-<token>"`, `data-sentence`, `data-token`, `data-story` (empty when no story is selected), and the `selected` class on exactly the selected word; `App` renders the story title and `.layout` wrapper around the reader and inspector, with selection state held in `App`.
- `frontend/src/api.ts`/`frontend/src/components/Inspector.tsx`: added `SelectRequest`/`SelectResponse`/`WordGlossResponse` types and `selectWord()` posting `{sentence, token, story_id}` (omitting `story_id` when none) to `/api/select`; `Inspector` renders the idle text, the gloss heading/translation/lemma/pos/pronunciation (with `(no pronunciation)` fallback) and sentence line, or the error text with word and sentence, with lookup links from the response using `target="_blank"` and `rel="noopener noreferrer"`.
- `app/web/static/style.css`/`frontend/src/components/Inspector.tsx`: added `.inspector.loading` rules next to the `.inspector.htmx-request` rules with identical declarations and apply the `loading` class while a lookup is in flight, keeping the previous inspector content mounted so its height is preserved.
- `frontend/src/App.tsx`: keyboard selection mirroring `app.js` — ArrowRight/`n` and ArrowLeft/`p` move with wrap-around, Escape clears the selection back to idle without a request (and invalidates any in-flight lookup), and keys are ignored while the target is an input, textarea, select, or contentEditable element.
- `frontend/src/App.tsx`: a request-sequence guard ignores stale `/api/select` responses so rapid clicks or key repeats show only the latest word's gloss.
- `frontend/src/App.tsx`: a rejected or non-OK select fetch renders `Could not look up this word.` in the inspector without lookup links, using the locally known word and sentence text.
- `frontend/src/App.test.tsx`: replaced the placeholder test with 9 tests covering token rendering and the `selected` class, gloss and miss responses, the delayed-fetch loading class, omitted `story_id`, keyboard wrap-around/Escape/text-entry guard, out-of-order stale responses, and rejected/non-OK fetches; `pnpm -C frontend test && pnpm -C frontend run typecheck && pnpm -C frontend run build && uv run pytest tests/web/test_react_shell.py -q` → exit 0 (9 frontend tests, 3 shell tests; build regenerated `app/web/static/react/`), and `uv run pytest -q && uv run ruff check . && uv run ruff format --check . && uv run pyright .` → 188 passed, all checks passed. Manual browser check at `/react` was not run: headless environment and port 33733 was already in use by another process.
- Post-completion fix: the built output in `app/web/static/react/` is no longer committed — it is gitignored and untracked (reversing the task 052 policy). Run `pnpm -C frontend run build` on a fresh clone before `uv run tutor` for `/react` and before the React shell tests; without a build, `/react` returns the existing 404 `React frontend build not found`.
