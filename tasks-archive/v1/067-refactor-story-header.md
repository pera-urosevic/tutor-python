# Refactor StoryHeader [DONE]

## Description

`StoryHeader` receives the whole `StoryStateResponse` though it only uses the
languages, the saved-story list, and the selected story id; it also formats dates
with a fragile string slice and never resets its inputs. Narrow the props, format
dates with a named `Intl.DateTimeFormat` helper, and make input resets explicit.

## Files

- `frontend/src/components/StoryHeader.tsx`
- `frontend/src/App.tsx`
- `frontend/src/components/StoryHeader.test.tsx`

## Checklist

- [x] Replace the `storyState` prop with only the values used: resolved target and native languages, `stories`, and `selectedStoryId` (check: `StoryHeader` no longer imports `StoryStateResponse`)
- [x] Add a named `formatStoryDate(createdAt: string): string` helper using `Intl.DateTimeFormat` instead of `created_at.slice(0, 16).replace("T", " ")` (check: a unit test covers the helper with explicit locale/time-zone options or asserts the title plus a formatted date)
- [x] Clear the topic input and the file input after a submit so the same file can be chosen again (check: a test submits twice and observes empty values after the first submit)
- [x] Update `StoryHeader.test.tsx` for the narrowed props and the reset behavior (check: the test file passes)
- [x] Run the frontend checks (check: typecheck and the full test suite exit 0)

## Verification

- Command: `pnpm -C frontend run typecheck && pnpm -C frontend run test`
- Expect: `exit 0`
- Manual: `none`

## Notes

- `App` still owns the `story?.target_lang ?? storyState.target_lang` resolution;
  pass the resolved strings down.
- The existing picker option text includes a date; update the expectation to the
  new deterministic format rather than keeping the old slice output.
- Do not change upload multipart fields or the confirm text.
- `StoryHeader` now takes `targetLang`, `nativeLang`, `stories`,
  `selectedStoryId`, `buttonsDisabled`, and the four callbacks; `App` resolves
  the languages from the story when present. Added an exported
  `formatStoryDate` that uses a module-level `Intl.DateTimeFormat("en", …,
  timeZone: "UTC")` and treats offset-less API timestamps as UTC. Topic and file
  inputs reset after submit. The picker option expectations changed to
  "Dec 13, 2026, 12:00 AM" / "Dec 14, 2026, 9:30 AM", the helper has a unit test,
  and the topic/upload tests submit twice. Ran `pnpm -C frontend run typecheck &&
  pnpm -C frontend run test` → exit 0 (62 tests).
