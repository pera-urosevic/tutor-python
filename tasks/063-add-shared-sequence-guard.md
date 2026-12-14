# Add shared sequence guard [DONE]

## Description

The "ignore this response if a newer request started" pattern is hand-rolled
three times: story fetching/polling, word selection, and `TranslationPractice`.
Replace the copies with one helper so the race guard is a single concept, and
make the `TranslationPractice` `finally` intent explicit.

## Files

- `frontend/src/hooks/useSequenceGuard.ts` or `frontend/src/utils/sequence.ts` (new)
- `frontend/src/hooks/useStoryState.ts`
- `frontend/src/hooks/useWordSelection.ts`
- `frontend/src/components/TranslationPractice.tsx`
- `frontend/src/App.test.tsx`
- `frontend/src/components/TranslationPractice.test.tsx`

## Checklist

- [x] Add one `useSequenceGuard` hook (or `isStale(sequence, ref)` util) that owns incrementing and comparing the sequence ref (check: only the helper touches sequence refs)
- [x] Use it in the story fetch/polling hook, the word-selection hook, and `TranslationPractice` (check: no duplicated `sequence !== ...current` comparisons remain)
- [x] Preserve stale-response behavior in every caller (check: the stale lookup, stale poll, and stale translation tests pass)
- [x] Add a comment in `TranslationPractice` explaining why `finally` only resets `isChecking` for the latest sequence, or reset it unconditionally if that is safe (check: the intent is explicit in the code)
- [x] Run the frontend checks (check: typecheck and the full test suite exit 0)

## Verification

- Command: `pnpm -C frontend run typecheck && pnpm -C frontend run test`
- Expect: `exit 0`
- Manual: `none`

## Notes

- Depends on tasks 060 and 061 (the hooks must exist first).
- Keep the same race semantics: a response is applied only when its sequence is
  still the latest, and starting a new request invalidates older ones.
- Do not change any API request or response shape.
- Added `frontend/src/hooks/useSequenceGuard.ts` (`next()` increments and returns
  the sequence, `isStale(sequence)` compares it against the latest) and replaced
  the hand-rolled refs in `useStoryState`, `useWordSelection`, and
  `TranslationPractice`. The polling catch no longer checks the sequence because
  both branches of the old check did nothing; behavior is unchanged. Documented
  why `TranslationPractice`'s `finally` only clears `isChecking` for the latest
  sequence (an unconditional reset would hide the loading state of a newer
  in-flight check). Ran `pnpm -C frontend run typecheck && pnpm -C frontend run
  test` → exit 0 (48 tests).
