# Increase Words advance delay to 5 seconds [DONE]

## Description

Words mode advances to the next round 1000 ms after a correct pick. Increase that delay to 5 seconds so the player has time to read the post-guess feedback, then load the next round automatically.

## Files

- `frontend/src/components/Words.tsx`
- `frontend/src/components/Words.test.tsx`

## Checklist

- [x] Change `ADVANCE_DELAY_MS` in `Words.tsx` from `1000` to `5000` (check: the constant reads `5000`)
- [x] Update the fake-timer auto-advance tests in `Words.test.tsx` to advance 5000 ms and assert the next round loads after it (check: `pnpm -C frontend run test` passes with the updated timings)
- [x] Run the checks (check: `pnpm -C frontend run test`, `pnpm -C frontend run typecheck`, `pnpm -C frontend run lint` all exit 0)

## Verification

- Command: `pnpm -C frontend run test && pnpm -C frontend run typecheck && pnpm -C frontend run lint`
- Expect: `exit 0`
- Manual: play Words, pick the correct option, confirm the next round loads after roughly 5 seconds, and confirm the timer is still cleared on unmount.

## Notes

- Keep the timer cleanup on unmount and the sequence-guard stale handling unchanged; only the delay value changes.
- Update the "after 1000 ms" wording in the Words mode section of `PLAN.md` when applying.- Item 1: `ADVANCE_DELAY_MS` changed from `1000` to `5000` in `frontend/src/components/Words.tsx`. Verified: the constant reads `5000`.
- Item 2: renamed the auto-advance test to "advances after 5000 ms", changed its pre-advance check from `999` to `4999` ms (the `+1` step still lands on 5000), and the unmount test advances `5000` ms. `pnpm -C frontend run test` → 119 passed.
- Item 3: ran the full suite (backend `uv run pytest`/`ruff check`/`ruff format --check`/`pyright` plus frontend `pnpm test`/`typecheck`/`lint`) → all exit 0 (267 backend tests, 119 frontend tests).
