# Fix translation correction keys [DONE]

## Description

`TranslationPractice` renders corrections with `key={index}`. Use a stable key
derived from the correction content so React reuses the right list item when a
new verdict arrives.

## Files

- `frontend/src/components/TranslationPractice.tsx`
- `frontend/src/components/TranslationPractice.test.tsx`

## Checklist

- [x] Replace `key={index}` with a stable key derived from `original` and `corrected` (check: the map callback no longer uses the index as the key)
- [x] Add a test that a second check response with different corrections replaces the list content correctly (check: the test passes)
- [x] Run the frontend checks (check: typecheck and the full test suite exit 0)

## Verification

- Command: `pnpm -C frontend run typecheck && pnpm -C frontend run test`
- Expect: `exit 0`
- Manual: `none`

## Notes

- Two corrections with the same original and corrected text are possible but
  unlikely; if that happens, include the explanation in the key to keep it unique.
- Do not change the rendered markup or classes.
- The key is `${original}::${corrected}::${explanation}`: content-based, and the
  explanation keeps it unique for the unlikely duplicate original/corrected
  pair. The new test submits twice and asserts the second correction list has
  the new content and a new DOM node (index keys would have reused the old one).
  Ran `pnpm -C frontend run lint && pnpm -C frontend run typecheck && pnpm -C
  frontend run test` → exit 0 (72 tests).
