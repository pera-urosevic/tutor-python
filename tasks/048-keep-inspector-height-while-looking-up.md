# Keep inspector height while looking up

## Description

The `Looking up…` indicator currently changes the height of the inspector panel: the old content stays visible and the indicator is appended after it. Instead, while a lookup is in flight, keep the previous inspector content in the layout but hidden, and show only `Looking up…` in its place. Because the hidden content still occupies space, the panel keeps the height it had before the request. The loading state is also delayed by 50ms: both hiding the content and showing the indicator wait, so a lookup that finishes faster produces no visible change. This applies to both mouse clicks and keyboard navigation, since they share the same HTMX request.

## Files

- `app/web/static/style.css`

## Checklist

- [x] Hide the previous inspector content during the request while keeping it in the layout (check: `style.css` sets `visibility: hidden` on the inspector's element children under `.inspector.htmx-request`)
- [x] Show only `Looking up…` during the request, positioned so it adds no height (check: the `.inspector.htmx-request::after` rule is absolutely positioned inside the inspector)
- [ ] Delay the loading state by 50ms so a lookup shorter than that shows no `Looking up…` flash (check: manual observation; `style.css` applies a 50ms animation delay to both the hidden content and the indicator)
- [ ] Keep the indicator aligned where the content was, inside the panel's padding (check: manual observation)
- [ ] Confirm both click and keyboard (`n`/`p`, arrow keys) lookups keep the panel height (check: manual observation)
- [x] Run the web selection tests (check: `uv run pytest tests/web/test_selection.py -q` exits 0)
- [x] Run the project checks (check: `uv run ruff check .`, `uv run ruff format --check .`, and `uv run pyright .` exit 0)

## Verification

- Command: `uv run pytest tests/web/test_selection.py -q`
- Expect: `exit 0`
- Manual: open the web app, note the inspector panel's height, click a word (and separately navigate with `n`/`p` or the arrow keys) and confirm `Looking up…` replaces the content without changing the panel's height; once the response arrives the panel may resize to fit the gloss. A lookup that completes in under 50ms should show no `Looking up…` flash at all.

## Notes

Only the loading state is in scope: the swapped-in gloss may still be taller or shorter than the panel was. Do not change the request flow, routes, templates, or `app.js`; both click and keyboard already post through the same `#inspector` HTMX indicator. Leave the translation feedback loading state (`.translation-feedback.htmx-request`) untouched. Keep tab indentation and the existing style conventions.

- `app/web/static/style.css`: `.inspector.htmx-request` now hides the panel's element children with `visibility: hidden` (instead of dimming the whole panel), and the `::after` indicator is absolutely positioned at `top: 1rem; left: 1.25rem` so it adds no height. The hidden content keeps the panel's pre-request height.
- `app/web/static/style.css`: both the content hiding and the indicator use a `50ms` animation delay with `forwards` fill (`inspector-hide` / `inspector-show` keyframes), so a lookup shorter than 50ms leaves the inspector unchanged. No JavaScript involved.
- `uv run pytest tests/web/test_selection.py -q` → 16 passed.
- `uv run ruff check .` → All checks passed; `uv run ruff format --check .` → 80 files already formatted; `uv run pyright .` → 0 errors, 0 warnings.
- The alignment, click/keyboard and 50ms-delay items are manual observations and remain unchecked until confirmed in the browser.
