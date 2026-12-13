# Convert reader and inspector to React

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

- [ ] Render the reader in `Reader.tsx` with the same markup contract as `story_body.html`: `.reader` article with `dir`, `.sentence` paragraphs, and word spans keeping `id="word-<sentence>-<token>"`, `data-sentence`, `data-token`, `data-story`, and the `selected` class on exactly the selected word (check: mocked ready state renders every token and only the clicked word gets `selected`)
- [ ] Post selections to `/api/select` from `api.ts` with `{sentence, token, story_id}` (omitting `story_id` when none) and render the response in `Inspector.tsx`: idle text, gloss heading/translation/lemma/pos/pronunciation with lookup links (`target="_blank"`, `rel="noopener noreferrer"`), or the error text with word and sentence links (check: gloss and miss responses render as in `inspector.html`)
- [ ] Show the loading state while a lookup is in flight by adding `.inspector.loading` rules next to the `.inspector.htmx-request` rules in `style.css` with identical declarations, and apply the `loading` class in `Inspector.tsx` (check: with a delayed mocked fetch the inspector shows "Looking up…" at its pre-request height, then the gloss)
- [ ] Support keyboard selection in `App.tsx`: ArrowRight/`n` and ArrowLeft/`p` move with wrap-around, Escape clears the selection back to idle without a request, and keys are ignored while the target is text entry (input, textarea, select, or contentEditable), mirroring `app.js` (check: dispatched keydown events move/clear the selection and do nothing from an input)
- [ ] Ignore stale lookup responses so rapid clicks or key repeats show only the latest word's gloss (check: two overlapping mocked responses resolving out of order leave the second word's gloss displayed)
- [ ] Show `Could not look up this word.` in the inspector when the fetch fails or returns non-OK, without lookup links (check: rejected mocked fetch renders the error text)

## Verification

- Command: `npm --prefix frontend test && npm --prefix frontend run typecheck && npm --prefix frontend run build && uv run pytest tests/web/test_react_shell.py -q`
- Expect: `exit 0`
- Manual: run `uv run tutor`, open `http://127.0.0.1:33733/react`, and click words and use the arrow keys, `n`/`p`, and Escape; the selection highlight and inspector must follow the pointer and keyboard, the inspector must keep its height while looking up, and typing in any text field must not move the selection.

## Notes

- Keep the word spans as plain `<span>` elements with click handlers — do not add `tabindex`, roles, or button semantics; accessibility changes are out of scope for the conversion.
- Keep the exact texts and classes from the templates and `service.py` constants (`Select a word`, `Could not look up this word.`, `(no pronunciation)`); lookup links come from the API response, never built client-side from `lookup_url`.
- Do not touch the HTMX page, templates, `app.js`, or Python code. The `.htmx-request` CSS rules stay until task 057 renames them away.
- Selection state lives in `App`; `Reader` and `Inspector` are presentational and receive data/callbacks as props. Types for the select request/response live in `api.ts`.
- Depends on tasks 050 and 052.
