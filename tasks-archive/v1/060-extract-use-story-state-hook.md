# Extract useStoryState hook [DONE]

## Description

Move the story fetch orchestration out of `App.tsx` into a `useStoryState` hook:
the story state, the story sequence ref, the initial fetch, the 2 second polling
loop, and `runStoryMutation`. This shrinks `App.tsx` and gives the polling effect
the same `cancelled` guard as the mount effect so both paths read consistently.

## Files

- `frontend/src/App.tsx`
- `frontend/src/hooks/useStoryState.ts` (new)
- `frontend/src/App.test.tsx`

## Checklist

- [x] Create `useStoryState` returning the minimal surface `App` needs (`storyState`, `pendingCount`, `buttonsDisabled`, `isGenerating`, `runStoryMutation`, and the state-reset helper) and move the existing behavior unchanged (check: no fetch or polling code remains in `App.tsx`)
- [x] Add a `cancelled` flag to the polling effect and check it alongside the sequence check in both `then` and `catch` (check: polling stops on unmount and a stale poll cannot apply state)
- [x] Keep applying a new story state resetting the word selection (check: selecting a word and then receiving a new story state clears the inspector)
- [x] Keep the existing polling and stale-response tests green (check: `pnpm -C frontend run test -- App` passes)
- [x] Run the frontend checks (check: typecheck and the full test suite exit 0)

## Verification

- Command: `pnpm -C frontend run typecheck && pnpm -C frontend run test`
- Expect: `exit 0`
- Manual: `none`

## Notes

- Item 1: added `frontend/src/hooks/useStoryState.ts` exposing `storyState`, `pendingCount`, `buttonsDisabled`, `isGenerating`, and `runStoryMutation`; `App.tsx` passes its `resetSelection` helper as `onStoryStateChange` and no longer contains story fetch or polling code. The state-reset helper stays in `App` because word selection moves in the next task.
- Item 2: the polling effect now has a `cancelled` flag checked together with the sequence guard in `then` and `catch`.
- Item 3: `applyStoryState` calls `onStoryStateChange` before storing the new state, so a new story state clears the selection and inspector; added an App test that selects a word and then applies a regenerated story state.
- Item 4: ran `pnpm -C frontend run test -- App` → 39 tests passed.
- Item 5: ran `pnpm -C frontend run typecheck && pnpm -C frontend run test` → exit 0, typecheck clean and 39 tests passed.
