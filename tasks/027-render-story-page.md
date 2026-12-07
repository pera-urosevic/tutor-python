# Render the story page [DONE]

## Description

Replace the placeholder index with a server-rendered story view: load the latest story from SQLite, show its title and languages, and render every sentence as a paragraph of word spans that later tasks can make interactive. Show an empty state when no story exists. No JavaScript or selection behavior yet.

## Files

- `app/web/app.py`
- `app/web/templates/index.html`
- `app/web/static/style.css`
- `tests/web/test_story_page.py`

## Checklist

- [x] Open the SQLite database at `settings.db_path` per request, load `latest_story()`, and close it in a `finally` block (check: test with a seeded temporary database)
- [x] Render the story title and target/native languages in the header (check: HTML contains the title)
- [x] Render each sentence as a paragraph and each token from `app.text.tokenize` as a span with `data-sentence` and `data-token` attributes (check: all words appear in order)
- [x] Show an empty-state message when no story is stored (check: empty database response contains the message)
- [x] Add CSS for the reader column and word spans (check: stylesheet contains the reader classes)
- [x] Write tests using a temporary `Database` from `tmp_path` and an injected `Settings` (check: `uv run pytest tests/web/test_story_page.py -q` exits 0)

## Verification

- Command: `uv run pytest tests/web/test_story_page.py -q`
- Expect: `exit 0`
- Manual: `none`

## Tests

- File: `tests/web/test_story_page.py`
- Command: `uv run pytest tests/web/test_story_page.py -q`
- Cases:
  - a seeded story renders its title, languages, sentences, and words
  - an empty database renders the empty-state message
  - a token containing `<script>` is escaped by Jinja autoescaping
  - word spans carry the expected `data-sentence`/`data-token` values

## Notes

Do not use the Textual widgets. Keep story text escaped by Jinja autoescaping. Do not add selection endpoints or JavaScript yet. Before completion run `uv run ruff check .`, `uv run ruff format --check .`, and `uv run pyright .`.

- Index route opens `Database(settings.db_path)` per request, loads `latest_story()` in `try/finally`, tokenizes sentences, and renders title/languages/word spans; empty state when no story. Added reader CSS and `tests/web/test_story_page.py`. `uv run pytest tests/web/test_story_page.py -q` → 5 passed; `ruff check`, `ruff format --check`, `pyright` → clean.
