# Pronounce the selected word on Enter

## Description

Wire `Enter` in `TutorApp` to an `action_pronounce` that resolves the selected token's gloss (using the fallback chain when missing) and plays its audio in a background thread worker, updating the inspector through messages.

## Files

- `app/main.py`

## Checklist

- [ ] Bind `enter` to `action_pronounce`
- [ ] Implement a `@work(thread=True, exclusive=True)` worker that looks up a missing gloss and synthesizes its audio
- [ ] Post gloss, loading, and error messages to the inspector instead of touching widgets from the thread
- [ ] Skip work when the selected token has no surrounding sentence

## Verification

- Command: `none`
- Expect: `manual`
- Manual: Select a word, press Enter, and confirm the inspector fills in and audio plays when a backend is available; rapid presses must not stack playback.

## Notes

Requires tasks 011, 014, and 017. Never update widgets directly from the thread worker. Run the project checks before completion.
