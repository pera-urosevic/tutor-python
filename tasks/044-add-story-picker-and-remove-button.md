# Add story picker and remove button [DONE]

## Description

Let the learner switch between saved stories from a dropdown above the reader and delete the story currently shown with a confirmed Remove button. The picker lists every stored story and stays in sync after generating, uploading, selecting, or deleting. Word lookup must read glosses from the story on screen instead of always from the newest one.

## Files

- `app/db.py`
- `app/web/app.py`
- `app/web/templates/partials/story_body.html`
- `app/web/templates/partials/story_picker.html` (new)
- `app/web/templates/partials/inspector.html`
- `app/web/static/app.js`
- `app/web/static/style.css`
- `tests/test_db.py`
- `tests/web/test_story_picker.py` (new)
- `tests/web/test_selection.py` (one hx-vals assertion updated)

## Checklist

- [x] Add `StorySummary`, `list_stories()`, `get_story(story_id)` and `delete_story(story_id)` to `Database`, keeping the log-don't-raise error style (check: new `tests/test_db.py` cases cover newest-first listing, fetch by id, deleting only the chosen row, and missing ids)
- [x] Render a picker above the reader with a story `<select>` (title plus short timestamp) and a Remove button, preselect the story on screen, keep it inside the single `#story` root so every HTMX response re-renders it, and add `hx-confirm` to Remove (check: `GET /` HTML contains every seeded title and the confirm attribute)
- [x] Add `GET /story/select` and `POST /story/delete`: selecting renders that story, deleting renders the newest remaining story or starts generation when none is left, and an unknown id on select returns 404 (check: route tests against a seeded database)
- [x] Make word lookup story-aware: carry the displayed story id on word spans, in the inspector out-of-band and retry controls, and in `app.js`, and have `/select` load that story instead of always the latest (check: selecting a word in an older story returns that story's gloss)
- [x] Style the picker row, select and Remove button like the existing masthead controls (check: `style.css` contains the picker rules)
- [x] Add `tests/web/test_story_picker.py` covering render, switch, confirmed delete, deleting the last story, 404, picker sync after generation, and lookup in an older story (check: `uv run pytest tests/web/test_story_picker.py tests/test_db.py -q` exits 0)

## Verification

- Command: `uv run pytest tests/web/test_story_picker.py tests/test_db.py -q`
- Expect: `exit 0`
- Manual: start the app, switch stories in the dropdown, remove one and accept the confirm dialog, and click a word in an older story to confirm the gloss matches that story.

## Notes

- Stories are identified by the SQLite `stories.id`; `StoryPayload` has no id, so keep the selected id in the template context.
- Keep the picker visible during generation when stories exist, with Remove disabled while no story is displayed; never cancel a running generation on select or delete.
- Duplicate titles are possible, so option labels must include the creation timestamp to disambiguate.
- `story_id` on `/select` stays optional for backward compatibility, but the UI always sends it.
- Use htmx's `hx-confirm` for the deletion prompt; no custom dialog JavaScript.
- Regenerate and upload continue to operate on the latest story.
- Do not change story prompts or glossing.
- Before completion run `uv run pytest`, `uv run ruff check .`, `uv run ruff format --check .`, and `uv run pyright .`.

- `app/db.py`: added `StorySummary` and `list_stories()` (newest first), `get_story(story_id)`, `delete_story(story_id)`; errors are logged and return `[]`/`None`/`False`.
- `app/web/app.py`: context now carries `stories` and `selected_story_id`; added `GET /story/select` (404 for unknown ids) and `POST /story/delete` (renders the newest remaining story or starts generation); `/select` accepts an optional `story_id` and loads that story.
- `app/web/templates/partials/story_picker.html` (new): story `<select>` with title + timestamp, `hx-get="/story/select"`, and a Remove button with `hx-confirm="Remove this story?"` (disabled without a selection).
- `app/web/templates/partials/story_body.html`: single `#story` root now includes the picker in every state, so generation, upload, selection, and deletion keep it in sync; word spans carry `data-story` and `story_id` in `hx-vals`.
- `app/web/templates/partials/inspector.html`, `app/web/static/app.js`: out-of-band word, retry button, and keyboard selection forward the story id.
- `app/web/static/style.css`: added `.story-picker`, `.story-select`, `.remove-story` (hover, disabled, focus-visible).
- Tests: `tests/test_db.py` covers listing, fetch, delete, missing ids, and logged errors; `tests/web/test_story_picker.py` covers render/selection, switching, 404, delete + newest remaining, delete-last generation, picker sync after generation, and older-story lookup. `tests/web/test_selection.py` hx-vals expectation updated for the added `story_id`.
- `uv run pytest tests/web/test_story_picker.py tests/test_db.py -q` → 29 passed; `uv run pytest -q` → 128 passed; `uv run ruff check .` → passed; `uv run ruff format --check .` → 75 files already formatted; `uv run pyright .` → 0 errors.
- Manual browser check (switch stories, confirm removal, look up a word in an older story) still needs user confirmation.
