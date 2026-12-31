# Replace test timing hacks [DONE]

## Description

The tests use `flushAsync` (ten microtask ticks) and an `advanceTimers` helper
that also drains ten promises. These counts are fragile and hide what each test is
waiting for. Replace them with explicit `waitFor`/`findBy*` waits while keeping
the fake-timer polling assertions deterministic.

## Files

- `frontend/src/App.test.tsx`
- `frontend/src/components/StoryHeader.test.tsx`
- `frontend/src/components/TranslationPractice.test.tsx`

## Checklist

- [x] Replace `flushAsync` with `waitFor` or `findBy*` queries (check: the helper is deleted and no test loops over `await Promise.resolve()`)
- [x] Replace the microtask loop in `advanceTimers` with `vi.advanceTimersByTimeAsync` inside `act`, followed by `waitFor` on the expected UI (check: polling tests keep fake timers and assert the same fetch call counts)
- [x] Keep stale-response tests deterministic by resolving the deferred promise and awaiting the resulting UI (check: no arbitrary tick counts remain)
- [x] Run the frontend tests (check: the full suite passes)

## Verification

- Command: `pnpm -C frontend run typecheck && pnpm -C frontend run test`
- Expect: `exit 0`
- Manual: `none`

## Notes

- Depends on task 066 (shared fixtures) to avoid conflicting edits.
- Do not remove coverage: the 1999 ms/1 ms polling boundary and the stale poll
  and stale lookup ordering tests must still assert call counts.
- If a wait is genuinely racy under fake timers, prefer `waitFor` with an
  explicit timeout over a fixed number of promise ticks.
- Deleted `flushAsync` from all three test files. `StoryHeader` and
  `TranslationPractice` now use `waitFor`; the fake-timer `App` tests use
  `advanceTimers(0)` after resolving a deferred, because `waitFor` cannot poll
  while Vitest fake timers own `setTimeout`/`setInterval`. `advanceTimers` is now
  just `act(vi.advanceTimersByTimeAsync(ms))`, whose async tick awaits a real
  macrotask and drains all pending promises; no promise-tick loops remain. Also
  stabilized the pre-existing flaky "clears feedback…" assertion with `waitFor`.
  Ran `pnpm -C frontend run typecheck && pnpm -C frontend run test` → exit 0
  (62 tests, repeated 6× green).
