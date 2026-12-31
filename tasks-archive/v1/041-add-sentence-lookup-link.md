# Add sentence lookup link to inspector [DONE]

## Description

Give the inspector a second lookup link for the whole sentence. Reuse the existing `lookup_url` template with the `{word}` placeholder replaced by the URL-encoded full sentence text, and render it below the gloss details with the sentence itself as the link text. Only show it in the gloss branch; when `lookup_url` is empty, render the sentence as plain text (mirroring the word heading behavior).

## Files

- `app/web/app.py`
- `app/web/templates/partials/inspector.html`
- `tests/web/test_gloss_lookup.py`
- `README.md`
- `PLAN.md`

## Checklist

- [x] In `/select`, build `sentence_lookup_link` from `lookup_url` with `{word}` replaced by `quote(selected_sentence.text)` and set it to `None` when `lookup_url` is empty
- [x] Pass the selected sentence text and the sentence link to the inspector context
- [x] In `inspector.html`, render the sentence below the `<dl>` details as `<a href="..." target="_blank" rel="noopener noreferrer">` when a link exists and as plain text otherwise, inside the gloss branch only
- [x] Update the `lookup_url` documentation in `README.md` and `PLAN.md` to mention that the inspector also links the whole sentence
- [x] Add web tests for the encoded sentence link, punctuation encoding, and the plain-text fallback when `lookup_url` is empty

## Verification

- Command: `uv run pytest tests/web/test_gloss_lookup.py -q`
- Expect: `exit 0`
- Manual: `none`

## Tests

- File: `tests/web/test_gloss_lookup.py`
- Command: `uv run pytest tests/web/test_gloss_lookup.py -q`
- Cases:
  - `/select` renders the sentence lookup link with the sentence URL-encoded (spaces become `%20` or `+`, punctuation is escaped)
  - the sentence link opens in a new tab with `rel="noopener noreferrer"`
  - an empty `lookup_url` renders the sentence as plain text with no sentence link
  - the sentence link is not rendered in the error or idle branches

## Notes

Reuse the existing `lookup_url` setting; do not add a new config key or environment variable. Substitute with `str.replace("{word}", quote(sentence))` rather than `str.format` so other braces in the URL stay literal. URL-encode the whole sentence, including spaces and punctuation. Do not change the word heading link, the gloss fields, or the inspector layout otherwise. Before completion run `uv run ruff check .`, `uv run ruff format --check .`, `uv run pyright .`, and the full `uv run pytest`.

- Items 1-2: `/select` now builds `sentence_lookup_link` with `str.replace("{word}", quote(selected_sentence.text))` (None when `lookup_url` is empty) and passes it plus `sentence_text` to the inspector.
- Item 3: `inspector.html` renders `<p class="inspector-sentence">` after the details list in the gloss branch, linked in a new tab when the link exists and plain text otherwise.
- Item 4: updated the `lookup_url` rows in the README settings table and PLAN.md section 5.
- Item 5: added `test_select_renders_sentence_lookup_link`, `test_select_encodes_sentence_in_lookup_link`, `test_select_renders_plain_sentence_when_lookup_url_empty`, and `test_select_does_not_render_sentence_link_on_error`.
- Verification: `uv run pytest tests/web/test_gloss_lookup.py -q` → 14 passed; `uv run ruff check .` → passed; `uv run ruff format --check .` → 71 files already formatted; `uv run pyright .` → 0 errors; full `uv run pytest -q` → 113 passed. Also fixed two stale assertions in `tests/web/test_story_page.py` (`es ⇒ en` and `h1.story-title`) left over from the story-page markup change in commit 9fcf20d.
