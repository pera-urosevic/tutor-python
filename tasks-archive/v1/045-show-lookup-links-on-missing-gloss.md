# Show lookup links when a gloss is missing [DONE]

## Description

When `/select` cannot find a gloss for the selected word, the inspector error branch only shows the error text and retry button, so the external word and sentence lookup links disappear exactly when they are most useful. Render both lookup links in the error branch too, mirroring the gloss branch: linked when `lookup_url` is set and plain text when it is empty.

## Files

- `app/web/app.py`
- `app/web/templates/partials/inspector.html`
- `tests/web/test_gloss_lookup.py`

## Checklist

- [x] Pass the selected word text (the token surface) to the inspector context in `/select`
- [x] Render the word lookup link (or plain word text) in the error branch of `inspector.html`, keeping the error message and retry button
- [x] Render the sentence lookup link (or plain sentence text) in the error branch, reusing `sentence_text`
- [x] Update `test_select_does_not_render_sentence_link_on_error` to expect both links and add a test for the plain-text fallback when `lookup_url` is empty
- [x] Run the glossary lookup tests and confirm they pass

## Verification

- Command: `uv run pytest tests/web/test_gloss_lookup.py -q`
- Expect: `exit 0`
- Manual: `none`

## Notes

Reuse the existing `lookup_link` and `sentence_lookup_link` context values; do not add a new config key. Keep `target="_blank"` and `rel="noopener noreferrer"` on both links. Use the same word heading and `inspector-sentence` paragraph markup as the gloss branch. Do not change the gloss, idle, or loading branches, and keep the existing error text and retry control. When `lookup_url` is empty, show the word and sentence as plain text. Before completion run `uv run ruff check .`, `uv run ruff format --check .`, `uv run pyright .`, and the full `uv run pytest`.

- Item 1: added `"word_text": surface` to the `/select` inspector context.
- Items 2-3: the error branch of `inspector.html` now renders the word heading and the `inspector-sentence` paragraph with the lookup links (plain text when `lookup_url` is empty), keeping the error message and retry button.
- Item 4: replaced `test_select_does_not_render_sentence_link_on_error` with `test_select_renders_lookup_links_on_error` and added `test_select_renders_plain_links_on_error_when_lookup_url_empty`.
- Item 5: `uv run pytest tests/web/test_gloss_lookup.py -q` -> 13 passed; `uv run pytest -q` -> 129 passed; `uv run ruff check .` -> passed; `uv run ruff format --check .` -> 76 files already formatted; `uv run pyright .` -> 0 errors.
- Follow-up: removed the "Try again" button from the inspector error branch, along with its `lookup_request` context and `.inspector-retry` CSS; tests updated. `uv run pytest -q` -> 129 passed; `uv run ruff check .`, `uv run ruff format --check .`, `uv run pyright .` -> all clean.
