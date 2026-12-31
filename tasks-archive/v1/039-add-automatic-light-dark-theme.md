# Add automatic light/dark theme [DONE]

## Description

Add a dark palette to the web UI that is applied automatically when the user's desktop/browser reports a dark color scheme, using the existing CSS custom properties and `prefers-color-scheme`, with no toggle or JavaScript.

## Files

- `app/web/static/style.css`
- `tests/web/test_app.py`

## Checklist

- [x] Keep the current `:root` values as the light default and override `--background`, `--foreground`, `--muted`, `--accent`, `--panel`, and `--border` inside `@media (prefers-color-scheme: dark)` (check: `style.css` contains the media query with all six overridden)
- [x] Declare `color-scheme: light dark` on `:root` so form controls and scrollbars follow the same preference (check: `style.css` contains the declaration)
- [x] Keep contrast readable in both schemes, especially the selected word and retry button, which pair `--accent` with `--panel` (check: inspect the dark values; text on accent stays legible)
- [x] Add a stylesheet test asserting the dark-scheme media query and `color-scheme` declaration are served (check: `uv run pytest tests/web/test_app.py -q` exits 0)

## Verification

- Command: `uv run pytest tests/web/test_app.py -q`
- Expect: `exit 0`
- Manual: start the app and switch the desktop between light and dark appearance; the page, inspector, input, and selected word should all follow the preference and stay readable.

## Notes

Use only the existing custom properties; do not add a manual theme toggle, JavaScript, or persisted preference. Do not change layout, typography, or class names. `prefers-color-scheme` reflects the desktop/browser setting, so no server-side configuration is involved. Before completion run `uv run pytest`, `uv run ruff check .`, `uv run ruff format --check .`, and `uv run pyright .`.

- Item 1: added `@media (prefers-color-scheme: dark)` overriding all six custom properties with a warm dark palette (`#1c1a17` background, `#e8e3da` foreground, `#a39b90` muted, `#6fbfa8` accent, `#26231f` panel, `#3d3831` border); the light `:root` values are unchanged.
- Item 2: declared `color-scheme: light dark` on `:root`.
- Item 3: computed contrast ratios: dark foreground/background 13.59:1, muted/background 6.32:1, accent/background 8.01:1, panel/accent 7.22:1; light panel/accent 5.80:1. All pass WCAG AA (4.5:1).
- Item 4: added `test_stylesheet_follows_desktop_color_scheme` in `tests/web/test_app.py`.
- Checks: `uv run pytest tests/web/test_app.py -q` → 5 passed; `uv run pytest -q` → 97 passed; `uv run ruff check .` → passed; `uv run ruff format --check .` → 68 files already formatted; `uv run pyright .` → 0 errors.
- Manual browser check (switch desktop between light and dark) still needs user confirmation.
