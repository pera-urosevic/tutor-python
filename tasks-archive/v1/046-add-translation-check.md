# Add translation practice with LLM feedback [DONE]

## Description

Add a translation practice panel below the story: a textarea for the learner's translation of the whole story and a `Check` button. Submitting posts the translation to the server, where the chat model reviews it against the story and returns a verdict, a corrected translation, and specific corrections. Render that feedback below the button. The panel is ephemeral: it lives inside `#story`, so switching or regenerating a story clears it, and nothing is stored in the database.

## Files

- `app/schemas.py`
- `app/chains.py`
- `app/web/service.py`
- `app/web/app.py`
- `app/web/templates/partials/story_body.html`
- `app/web/templates/partials/translation_feedback.html` (new)
- `app/web/static/style.css`
- `tests/test_chains.py`
- `tests/web/test_translation_check.py` (new)

## Checklist

- [x] Add `TranslationCorrection` (`original`, `corrected`, `explanation`) and `TranslationFeedback` (`verdict`, `corrected_translation`, `corrections`) to `app/schemas.py`, and add `check_translation(settings, story, translation)` to `app/chains.py` with a prompt that includes the story text, the learner's translation, and both language names, using `with_structured_output(TranslationFeedback)` (check: `tests/test_chains.py` asserts the prompt carries the story, the translation, and both languages, and that a failing model returns `None`)
- [x] Add `POST /translation/check` in `app/web/app.py` accepting `translation` and optional `story_id`, loading that story or the latest one, returning 404 for a missing story, and rendering the feedback partial with an inline message for an empty translation or a failed check (check: route tests cover success, empty input, model failure, and 404)
- [x] Render the practice panel below the story in `story_body.html` with a `translation` textarea, a hidden `story_id`, a `Check` submit button, and an empty `#translation-feedback` target wired with `hx-post="/translation/check"`, `hx-target`, `hx-swap="outerHTML"`, and `hx-indicator` (check: `GET /` HTML contains the form, textarea, button, and feedback target)
- [x] Add `partials/translation_feedback.html` rendering the verdict, the corrected translation, and every correction's original text, corrected text, and explanation, with an error branch for a failed check (check: a checked response contains all three fields)
- [x] Style the practice section, textarea, check button, and feedback/corrections list with the existing CSS variables so light and dark themes both work (check: `style.css` contains the new rules)
- [x] Add `tests/web/test_translation_check.py` covering panel rendering, a successful check, an empty submission that never calls the model, a model failure, checking an older story by id, and the 404 case (check: `uv run pytest tests/web/test_translation_check.py tests/test_chains.py -q` exits 0)

## Verification

- Command: `uv run pytest tests/web/test_translation_check.py tests/test_chains.py -q`
- Expect: `exit 0`
- Manual: open a story in the browser, type a translation, click `Check`, and confirm the feedback appears below the button; switch stories and confirm the textarea and feedback are cleared.

## Notes

Do not persist the translation or feedback: no database table, migration, or config key. Keep the panel inside `#story` and send the displayed story id, so checking an older story reviews that story rather than the latest one. Keep `app.js` unchanged; its `isTextEntry` guard already ignores typing in a textarea. Mirror `lookup_gloss`'s two-attempt pattern, returning `None` when both attempts fail. Ask for the verdict and explanations in `native_lang` while the corrected translation stays in `target_lang`. Put the empty-input and failure messages in `app/web/service.py` next to the existing text constants. Before completion run `uv run ruff check .`, `uv run ruff format --check .`, `uv run pyright .`, and the full `uv run pytest`.

- Item 1: added `TranslationCorrection`/`TranslationFeedback` to `app/schemas.py` and `TRANSLATION_PROMPT` plus `check_translation` (two attempts, `None` on failure) to `app/chains.py`; `uv run pytest tests/test_chains.py -q` → 19 passed.
- Item 2: added `POST /translation/check` to `app/web/app.py` and the empty/failure text constants and `check_story_translation` wrapper to `app/web/service.py`; `uv run pytest tests/web/test_translation_check.py -q` → 6 passed.
- Items 3-4: added the practice panel to `story_body.html` and the new `partials/translation_feedback.html`; the web tests assert the panel markup and the rendered verdict, corrected translation, and correction explanation.
- Item 5: added the translation styles to `style.css` using the existing custom properties; no automated test, manual browser check pending.
- Item 6: added `tests/web/test_translation_check.py` and three `tests/test_chains.py` cases; `uv run pytest tests/web/test_translation_check.py tests/test_chains.py -q` → 25 passed.
- Final checks: `uv run pytest -q` → 138 passed; `uv run ruff check .` → passed; `uv run ruff format --check .` → 78 files already formatted; `uv run pyright .` → 0 errors.
- Manual browser check (type a translation, click Check, switch stories) still needs user confirmation.
- Follow-up: removed the `Translate the story` label, matched the textarea and button to the existing input/button styles, and cleared the previous feedback on submit in `app.js`. Then removed `corrected_translation` from the schema, prompt, partial, and CSS so only corrections render, capped each explanation at one sentence in the prompt, and added a static-asset test for the submit handler. `uv run pytest -q` → 139 passed; `uv run ruff check .` → passed; `uv run ruff format --check .` → 78 files already formatted; `uv run pyright .` → 0 errors.
