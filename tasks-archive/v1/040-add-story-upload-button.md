# Add story upload button [DONE]

## Description

Let the learner read their own text: add an "Upload story" button with a `.txt` file picker next to the existing "New story" form. The uploaded text is split into sentences at sentence punctuation, saved as the latest story in SQLite (title = filename stem, empty gloss lists), and rendered by the existing reader. Word selection keeps working through the current fallback: `/select` misses the empty gloss list and runs `lookup_missing_gloss` as it already does for generated stories. Invalid files show an inline error message without disturbing the current story.

## Files

- `app/web/templates/index.html`
- `app/web/templates/partials/story_body.html`
- `app/web/static/style.css`
- `app/web/app.py`
- `app/web/service.py`
- `tests/web/test_story_upload.py`

## Checklist

- [x] Add an upload form in `index.html` with `<input type="file" name="story_file" accept=".txt,text/plain">` and an "Upload story" submit button, posting to `/story/upload` with `hx-target="#story"` and `hx-swap="outerHTML"`, outside the `#story` swap target (check: `GET /` HTML contains the file input and the button)
- [x] Add `split_sentences(text)` in `app/web/service.py` that splits on `.`, `!`, `?` followed by whitespace, strips each part, and drops empty parts (check: unit test with `"Hello there. How are you! Fine? Yes."` yields 4 sentences)
- [x] Add a helper in `app/web/service.py` that builds a `StoryPayload` from the uploaded text: title = filename stem, `target_lang`/`native_lang` from settings, one `SentencePayload` per sentence with `glosses=[]` (check: unit test asserts title, languages, and empty gloss lists)
- [x] Add `POST /story/upload` in `app/web/app.py` accepting an `UploadFile`, saving the payload with `Database.save_story`, and rendering the ready story partial (check: an httpx multipart post of a `.txt` file persists the story and the response renders the filename stem as the title)
- [x] Return the current story state plus an inline error message (e.g. "Could not read that file.") for non-`.txt` filenames, empty or whitespace-only files, and invalid UTF-8, keeping the current story visible (check: tests assert the error message renders and the existing story remains)
- [x] Style the upload form so it sits inline with the existing topic input and "New story" button (check: `style.css` contains a rule for the upload input/button)

## Verification

- Command: `uv run pytest tests/web/test_story_upload.py -q`
- Expect: `exit 0`
- Manual: start the app, click "Upload story", pick a small `.txt` file, and confirm the story renders with the filename as title and that clicking a word shows its gloss via the fallback lookup.

## Tests

- File: `tests/web/test_story_upload.py`
- Command: `uv run pytest tests/web/test_story_upload.py -q`
- Cases:
  - `GET /` renders the upload button and file input
  - a multipart `.txt` upload is saved as the latest story and rendered with the filename stem as title
  - `split_sentences` splits on `.`, `!`, `?` and drops empty parts
  - the built payload carries the configured languages and empty gloss lists
  - non-`.txt`, empty, and invalid-UTF-8 uploads render the inline error message and keep the current story
  - selecting a word in an uploaded story goes through `lookup_missing_gloss` (mocked chain)

## Notes

- Upload is synchronous: no LLM call and no `StoryGenerator` change. `python-multipart` is already a dependency; use FastAPI's `UploadFile`/`File`.
- Glosses are eager on upload: `gloss_story` glosses every word of every sentence (reusing `lookup_missing_gloss`, so results are also cached in SQLite) before the story is saved; the work runs in a background thread with the existing "Generating story..." polling state. `/select` then finds glosses directly. Do not add batch gloss generation.
- Do not reuse the generation "error" state for upload errors — its "Try again" button regenerates via the LLM. Render the current story state with a separate `upload_error` flag instead.
- Sentence splitting has no special handling for abbreviations or decimals; only split on `.!?` followed by whitespace.
- If the filename stem is empty, fall back to a fixed title such as "Uploaded story".
- Keep the upload form outside the `#story` swap so it survives story swaps, like the topic input.
- Known edge case, out of scope: if a generation is still running when an upload lands, the background thread may overwrite it later (newest row wins). Do not try to cancel generation here.
- Before completion run `uv run pytest`, `uv run ruff check .`, `uv run ruff format --check .`, and `uv run pyright .`.

- Item 1: added the upload form to `index.html` (file input `story_file`, `.txt,text/plain`, "Upload story" button, `hx-post="/story/upload"`, `hx-target="#story"`, `hx-swap="outerHTML"`, `hx-encoding="multipart/form-data"`) outside `#story`; `GET /` HTML contains the input and button.
- Item 2: added `split_sentences` in `app/web/service.py`; `"Hello there. How are you! Fine? Yes."` yields 4 sentences and empty parts are dropped.
- Item 3: added `build_uploaded_story` in `app/web/service.py` (filename stem or "Uploaded story", settings languages, one sentence per part with `glosses=[]`); covered by tests.
- Item 4: added `POST /story/upload` with `Annotated[UploadFile, File()]`, saving via `Database.save_story` and rendering the ready story partial; a multipart `.txt` post persists the story and renders the filename stem as title.
- Item 5: invalid uploads (non-`.txt`, empty/whitespace, invalid UTF-8) render `upload_error` ("Could not read that file.") with the current story kept visible; no generation error state is reused.
- Item 6: styled `.story-actions` (inline row), `.upload-story-form`, `.story-file`, and `.upload-story` in `style.css`.
- Checks: `uv run pytest tests/web/test_story_upload.py -q` → 11 passed; `uv run pytest -q` → 106 passed, 2 pre-existing failures in `tests/web/test_story_page.py` (it expects `<h2>` and `→` while the committed template renders `<h1>` and `⇒`; unrelated and untouched); `uv run ruff check .` → passed; `uv run ruff format --check .` → 70 files already formatted; `uv run pyright .` → 0 errors.
- Manual browser check (upload a small `.txt` and click a word for the fallback gloss) still needs user confirmation.