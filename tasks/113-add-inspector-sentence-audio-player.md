# Add sentence audio player to the Inspector

## Description

Consume `SelectResponse.audio_url` in the frontend and add a play/pause control to the Inspector's gloss view. The Inspector owns one hidden `<audio>` element, plays the selected word's sentence, toggles pause/resume, shows a loading state while starting playback, resets when the selection changes or unmounts, and shows `Could not play audio.` inline on failure.

## Files

- `frontend/src/api.ts`
- `frontend/src/api.test.ts`
- `frontend/src/hooks/useWordSelection.ts`
- `frontend/src/components/Inspector.tsx`
- `frontend/src/components/Inspector.module.css`
- `frontend/src/components/Inspector.test.tsx`
- `frontend/src/test/fixtures.ts`
- `frontend/src/App.test.tsx`
- `frontend/src/components/StoryBody.test.tsx`
- `PLAN.md`

## Checklist

- [x] Add `audio_url: string | null` to the `SelectResponse` type and strict parser in `api.ts`, set `audio_url: null` in `useWordSelection`'s error result, and update test fixtures (check: `api.test.ts` accepts a URL and null and rejects a missing or non-string `audio_url`)
- [x] In `Inspector.tsx`, render a play/pause button in the gloss view only when `result.gloss !== null` and `result.audio_url !== null`, using a hidden `<audio>` element whose src is `audio_url`; hide it in idle, error, glossary-missing, and null-audio states (check: `Inspector.test.tsx` asserts button visibility per state)
- [x] Toggle playback: the button has accessible name `Listen sentence` when paused/ended and `Pause sentence` while playing, is disabled and `aria-busy` while starting, and calls `play()`/`pause()` on the hidden audio element (check: `Inspector.test.tsx` mocks `HTMLMediaElement.play`/`pause` and asserts the toggle and loading state)
- [x] Reset playback (pause, clear source/state) when `audio_url` changes due to a new selection or on unmount, and show `Could not play audio.` in a `role="alert"` inline message on the audio element's error event until the next play attempt (check: `Inspector.test.tsx` covers selection change reset, error message, and clearing the error on retry)
- [x] Style the control and error using existing theme variables and add the sentence audio/UI notes to `PLAN.md` (check: `Inspector.module.css` uses only existing CSS custom properties; `PLAN.md` mentions the play/pause button and error text)
- [x] Run the checks (check: `pnpm -C frontend run test && pnpm -C frontend run typecheck && pnpm -C frontend run lint` all exit 0)

## Verification

- Command: `pnpm -C frontend run test && pnpm -C frontend run typecheck && pnpm -C frontend run lint`
- Expect: `exit 0`
- Manual: with task 112 applied and `tts` on PATH, generate a story, select a word with a gloss, click Play, hear the sentence, click Pause, resume, switch to a word in another sentence and confirm the previous audio stops and the control resets.

## Notes

- Depends on task 112 for `GET /api/audio` and `SelectResponse.audio_url`.
- Show the button only in the gloss view and only when `audio_url` is non-null; no play controls in Reader sentences, Words mode, or Translation practice.
- Keep the single hidden `<audio>` element owned by the Inspector; do not create new `Audio` objects per click, and stop audio when the component unmounts.
- Do not fetch the audio manually in JS; let the `<audio>` element request `audio_url` so the browser applies the cache header.
- Do not edit completed task files in `tasks/`; they are history.

- Item 1: added `audio_url: string | null` to `SelectResponse` and its strict parser, set `audio_url: null` in `useWordSelection`'s error result, and updated fixtures; `api.test.ts` covers URL, null, missing, and non-string values.
- Item 2: `Inspector` renders `Listen sentence`/`Pause sentence` only in the gloss view with a non-null `audio_url`, backed by one hidden `<audio>` element, and hides it in idle, error, glossary-missing, null-audio, and unmounted states; `Inspector.test.tsx` covers visibility.
- Item 3: playback toggles via `play()`/`pause()`, shows the disabled `aria-busy` starting state, and switches button labels between `Listen sentence` and `Pause sentence`; `Inspector.test.tsx` covers both with mocked media methods.
- Item 4: changing `audio_url` or unmounting pauses and resets playback, and an audio error shows `Could not play audio.` in a `role="alert"` until the next play attempt; `Inspector.test.tsx` covers selection-change reset, unmount, error, and retry.
- Item 5: styled the control and error in `Inspector.module.css` using existing CSS custom properties and documented the Inspector audio UI in `PLAN.md`.
- Item 6: `pnpm -C frontend run test && pnpm -C frontend run typecheck && pnpm -C frontend run lint` passed (129 tests, no type or lint errors).
