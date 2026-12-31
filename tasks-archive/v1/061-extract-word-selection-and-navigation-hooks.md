# Extract word selection and navigation hooks [DONE]

## Description

Move the word-selection state machine and the global keydown handling out of
`App.tsx` into `useWordSelection` and `useWordNavigation`. While moving them, fix
the two keyboard edge cases from the review and replace the inline eight-field
`SelectResponse` literal in the catch handler with a `selectError` factory.

## Files

- `frontend/src/App.tsx`
- `frontend/src/hooks/useWordSelection.ts` (new)
- `frontend/src/hooks/useWordNavigation.ts` (new)
- `frontend/src/App.test.tsx`

## Checklist

- [x] Extract `useWordSelection` owning `selected`, `inspectorResult`, `isLookingUp`, the select sequence ref, `handleSelect`, and `handleClearSelection` (check: `App.tsx` no longer declares them)
- [x] Add a `selectError(...)` factory for the catch-handler response and use it so the success and failure paths are parallel (check: the inline eight-field literal is gone)
- [x] Ignore shortcuts when `ctrlKey`, `metaKey`, or `altKey` is set so Ctrl+N/Cmd+P are not `preventDefault`ed (check: a test fires a modified key and the selection does not change)
- [x] Handle `Escape` before the `words.length === 0` early return so clearing still works with no words (check: a test asserts Escape is still handled when the reader has no words)
- [x] Extract `useWordNavigation` for the keydown effect and keep wrap-around behavior (check: exactly one effect registers the listener and the arrow/n/p tests pass)
- [x] Run the frontend checks (check: typecheck and the full test suite exit 0)

## Verification

- Command: `pnpm -C frontend run typecheck && pnpm -C frontend run test`
- Expect: `exit 0`
- Manual: `none`

## Notes

- Behavior-preserving except for the modifier guard and the Escape ordering,
  which are the corrections the review asks for.
- Keep `isTextEntry` handling: keys from inputs, textareas, selects, and
  content-editable elements must still be ignored.
- The shared sequence guard is a later task; do not add it here beyond moving the
  existing ref usage into the hook.
- Items 1-2: added `frontend/src/hooks/useWordSelection.ts` owning `selected`,
  `inspectorResult`, `isLookingUp`, the sequence ref, `handleSelect`, and
  `handleClearSelection`; the story-change reset uses the adjust-during-render
  pattern (`previousStoryState` guard) so it still runs before commit; the catch
  handler now uses a module-level `selectError(...)` factory.
- Items 3 and 5: added `frontend/src/hooks/useWordNavigation.ts` with the single
  keydown effect and unchanged wrap-around; keys with `ctrlKey`, `metaKey`, or
  `altKey` are ignored before any `preventDefault`. Added an App test firing
  modified keys (selection and request count unchanged, `fireEvent` returns true).
- Item 4: `Escape` is handled before the `words.length === 0` early return; added
  an App test rendering an empty story and asserting Escape calls `preventDefault`
  (`fireEvent.keyDown` returns false).
- Item 6: ran `pnpm -C frontend run typecheck && pnpm -C frontend run test` →
  exit 0, typecheck clean, 41 tests passed.
