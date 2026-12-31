# Add configurable lookup URL [DONE]

## Description

Add a `lookup_url` setting so the word heading in the web inspector links to an external lookup page. The URL is a template: the selected word, URL-encoded, replaces the `{word}` placeholder. The default is `https://translate.google.com/?text={word}`; an empty value hides the link.

## Files

- `app/config.py`
- `app/web/app.py`
- `app/web/templates/partials/inspector.html`
- `tests/test_config.py`
- `tests/web/test_gloss_lookup.py`
- `README.md`
- `PLAN.md`

## Checklist

- [x] Add `lookup_url: str = "https://translate.google.com/?text={word}"` to `Settings`
- [x] Build the link in the `/select` context by substituting `{word}` with `urllib.parse.quote(surface)`; set it to `None` when `lookup_url` is empty
- [x] In `inspector.html`, render the word heading as `<a href="{{ lookup_link }}" target="_blank" rel="noopener noreferrer">` when a link exists and as plain text otherwise, keeping the existing `dir="{{ direction }}"` attribute
- [x] Document `lookup_url` in the README settings table and the `PLAN.md` configuration key list
- [x] Add config tests for the Google Translate default, TOML and `TUTOR_LOOKUP_URL` overrides, and an empty value
- [x] Add web tests asserting the inspector renders the encoded link for a gloss and hides it when `lookup_url` is empty

## Verification

- Command: `uv run pytest tests/test_config.py tests/web/test_gloss_lookup.py -q`
- Expect: `exit 0`
- Manual: `none`

## Notes

Only the `{word}` placeholder is supported; substitute it with `str.replace` rather than `str.format` so any other braces in the URL stay literal. URL-encode the word so punctuation and spaces are safe. The link opens in a new tab and must not change the gloss fields or the rest of the inspector layout. The `TUTOR_LOOKUP_URL` environment variable works through the existing field loop in `load_config`; do not add special-casing. Before completion run `uv run ruff check .`, `uv run ruff format --check .`, and `uv run pyright .`.

- Item 1: added `lookup_url` to `Settings` with the Google Translate default; `uv run pytest tests/test_config.py -q` → 12 passed.
- Item 2: `/select` builds `lookup_link` with `str.replace("{word}", quote(surface))` and sets it to `None` for an empty `lookup_url`; passed to the inspector context.
- Item 3: `inspector.html` wraps the word heading in a `target="_blank" rel="noopener noreferrer"` link when `lookup_link` is set, plain text otherwise; `dir` attribute unchanged.
- Item 4: added the `lookup_url` row to the README settings table, the key to the PLAN.md key list, and a behavior bullet in PLAN.md section 5.
- Item 5: added the default assertion plus TOML override, `TUTOR_LOOKUP_URL` override, and empty-value tests in `tests/test_config.py`.
- Item 6: added `test_select_renders_lookup_link`, `test_select_encodes_word_in_lookup_link` (`¿Qué?` → `%C2%BFQu%C3%A9%3F`), and `test_select_hides_lookup_link_when_lookup_url_empty` in `tests/web/test_gloss_lookup.py`.
- Final checks: `uv run pytest tests/test_config.py tests/web/test_gloss_lookup.py -q` → 24 passed; `uv run pytest -q` → 93 passed; `uv run ruff check .` → passed; `uv run ruff format --check .` → 66 files already formatted; `uv run pyright .` → 0 errors.
