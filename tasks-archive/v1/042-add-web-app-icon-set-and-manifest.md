# Add web app icon set and manifest [DONE]

## Description

Finish the favicon work already started in the working tree: the new icon files (`favicon.ico`, `favicon-16x16.png`, `favicon-32x32.png`, `apple-touch-icon.png`, `android-chrome-192x192.png`) and `site.webmanifest` exist but only the `.ico` is referenced. Link the full icon set from `base.html`, give the manifest useful metadata, fix its icon path for the `/static` mount, and remove the now-unused `favicon.png`.

## Files

- `app/web/templates/base.html`
- `app/web/static/site.webmanifest`
- `app/web/static/favicon.png` (delete)
- `tests/web/test_app.py`

## Checklist

- [x] In `base.html`, keep the `favicon.ico` link and add `<link>` tags for `favicon-16x16.png`, `favicon-32x32.png`, `apple-touch-icon.png`, and `rel="manifest"` pointing at `/static/site.webmanifest`
- [x] Set `name` and `short_name` in `site.webmanifest` to `Tutor` (matching `APP_TITLE`/`pyproject.toml`) and change the icon `src` to `/static/android-chrome-192x192.png`
- [x] Delete `app/web/static/favicon.png` and confirm it is no longer referenced (check: `grep -rn "favicon.png" app tests` finds nothing)
- [x] Add tests asserting the home page `<head>` links each icon/manifest path and that `/static/site.webmanifest` returns valid JSON with `name == "Tutor"` (check: `uv run pytest tests/web/test_app.py -q` exits 0)

## Verification

- Command: `uv run pytest tests/web/test_app.py -q`
- Expect: `exit 0`
- Manual: start the app, open it in a browser, and confirm the tab icon renders and DevTools shows no 404s for `/static/favicon*`, `/static/apple-touch-icon.png`, `/static/android-chrome-192x192.png`, or `/static/site.webmanifest`.

## Notes

Do not rename or regenerate the icon image files; they are already in the working tree. Keep the existing head order and indentation (tabs) in `base.html`. The manifest is served from `/static`, so its icon `src` must include the `/static` prefix or the icon 404s. Do not add a 512px icon or service worker. Before completion run `uv run ruff check .`, `uv run ruff format --check .`, and `uv run pyright .`.

- Item 1: added `favicon-32x32.png`, `favicon-16x16.png`, `apple-touch-icon.png` (180x180) and `rel="manifest"` link tags to `base.html`; existing `.ico` link kept.
- Item 2: set `name` and `short_name` to `Tutor` and changed the manifest icon `src` to `/static/android-chrome-192x192.png`.
- Item 3: deleted `app/web/static/favicon.png`; `grep -rn "favicon.png" app tests` finds nothing.
- Item 4: added `test_home_page_links_icon_set` and `test_web_manifest_is_served` in `tests/web/test_app.py`; `uv run pytest tests/web/test_app.py -q` → 7 passed.
- Final checks: `uv run pytest -q` → 115 passed; `uv run ruff check .` → passed; `uv run ruff format --check .` → 72 files already formatted; `uv run pyright .` → 0 errors. PLAN.md was not changed because it does not describe icons.
- Manual browser check confirmed by the user: tab icon renders and no 404s for the new static files.
