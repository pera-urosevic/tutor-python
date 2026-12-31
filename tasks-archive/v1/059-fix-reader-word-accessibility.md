# Fix Reader word accessibility [DONE]

## Description

Make each clickable word in the reader operable by keyboard and understandable to
screen readers. Words are currently plain `<span>` elements with only an `onClick`
handler, so assistive-technology users cannot select them. Also stop emitting an
empty `data-story` attribute when there is no selected story.

## Files

- `frontend/src/components/Reader.tsx`
- `frontend/src/components/Reader.test.tsx` (new)

## Checklist

- [x] Give each word span `role="button"`, `tabIndex={0}`, and an `onKeyDown` handler that calls `onSelect` for `Enter` and `Space`, preventing the default Space scroll (check: a test fires each key on a word and the select callback runs)
- [x] Expose selection with `aria-pressed` (or `aria-current`) matching the existing `selected` class (check: the test asserts the attribute toggles after selecting a word)
- [x] Render `data-story` only when `storyId !== null` instead of `data-story={storyId ?? ""}` (check: the attribute is absent when `storyId` is null)
- [x] Add `frontend/src/components/Reader.test.tsx` rendering `Reader` directly with mock props and covering click, Enter, Space, selection attributes, and `data-story` (check: the new test file passes)
- [x] Run the frontend checks (check: typecheck and the full test suite exit 0)

## Verification

- Command: `pnpm -C frontend run typecheck && pnpm -C frontend run test`
- Expect: `exit 0`
- Manual: `none`

## Notes

- Keep the existing markup structure, class names, sentence/token `id`s, and
  `data-sentence`/`data-token` attributes; only the accessibility semantics and
  the `data-story` condition change.
- Do not turn words into `<button>` elements unless the layout is checked, since
  the current CSS styles the `.word` span.
- No backend or API changes.
- Added `role="button"`, `tabIndex={0}`, `aria-pressed` and an `onKeyDown`
  handler (Enter/Space, `preventDefault` on Space) to each word span in
  `Reader.tsx`; `data-story` is now spread only when `storyId !== null`.
- Added `Reader.test.tsx` with 7 tests covering click, Enter, Space (including
  default prevention), ignored keys, button semantics, `aria-pressed`/`selected`
  and the `data-story` condition.
- Updated the stale `data-story=""` assertion in `App.test.tsx` (line 301) to
  expect the attribute to be absent, matching the new behavior.
- Ran `pnpm -C frontend run typecheck && pnpm -C frontend run test` → exit 0
  (38 tests passed).
- Observed an unrelated flaky failure once in `TranslationPractice.test.tsx`
  ("clears feedback and re-enables Check when the selected story changes");
  it passed on the two subsequent full runs. Left untouched.
