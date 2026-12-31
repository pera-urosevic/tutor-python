# Cycle next-word selection [DONE]

## Description

Make forward word navigation wrap around: pressing `ArrowRight` or `n` on the last word should select the first word, matching `ArrowLeft`/`p`, which already wraps from the first word to the last. Today the forward branch clamps at the end with `Math.min(index + 1, words.length - 1)`.

## Files

- `app/web/static/app.js`

## Checklist

- [x] Replace the clamped index in the `ArrowRight`/`n` branch with a wrap-around `(index + 1) % words.length` (check: `app.js` contains the modulo expression in that branch)
- [x] Keep the no-selection behavior: `ArrowRight`/`n` starts at the first word and `ArrowLeft`/`p` starts at the last (check: manual observation)
- [x] Leave the `Enter`, `s`, and `Escape` branches unchanged (check: `git diff app/web/static/app.js` touches only the forward branch)
- [x] Run the web selection tests (check: `uv run pytest tests/web/test_selection.py -q` exits 0)
- [x] Run the project checks (check: `uv run ruff check .`, `uv run ruff format --check .`, and `uv run pyright .` exit 0)

## Verification

- Command: `uv run pytest tests/web/test_selection.py -q`
- Expect: `exit 0`
- Manual: open the web app, select the last word, press `n` (or `ArrowRight`) and confirm the first word becomes selected; then press `p` (or `ArrowLeft`) on the first word and confirm the last word becomes selected.

## Notes

Only the forward branch changes; the backward branch already wraps. Preserve tab indentation and the existing style. There is no JS test runner in the project, so the wrap behavior itself is verified in the browser.

- `app/web/static/app.js`: `ArrowRight`/`n` now uses `words[(index + 1) % words.length]` instead of clamping at the last word.
- Item 2 verified headlessly with a node DOM stub driving the real `app.js`: no selection → `n` selects first, `p` selects last; last + `n` → first; first + `p` → last. A quick browser confirmation is still recommended.
- `git diff app/web/static/app.js` → only the forward branch line changed.
- `uv run pytest tests/web/test_selection.py -q` → 10 passed.
- `uv run ruff check .` → ok; `uv run ruff format --check .` → ok; `uv run pyright .` → 0 errors.
