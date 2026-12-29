# Tutor

## Core Stack

- **Web UI:** **FastAPI** + **React** (Vite + TypeScript) — a JSON API under `/api` and a single-page React frontend built into `backend/web/static/react/`, with mouse and keyboard interaction in the browser. Sync routes run in FastAPI's threadpool so LLM work never blocks the event loop.
- **LLM orchestration:** **LangChain** with Pydantic structured output. `with_structured_output(...)` on the chat model for plain chains; `create_agent(response_format=...)` if an agent is used. Local-first: the chat model points at a local OpenAI-compatible server via `langchain-openai`, configured with the active profile's `ai_url` and `ai_key`; profiles live in the SQLite database selected by `TUTOR_DB_PATH`.
- **Storage:** **SQLite** for profiles, stories, glosses, and sentence audio.

---

## Architecture & Data Flow

### 1. Story & Metadata Generation (LangChain)

The LLM returns the story and per-sentence glosses in one typed payload:

```python
from pydantic import BaseModel


class WordGloss(BaseModel):
	surface: str
	lemma: str
	translation: str
	pos: str
	pronunciation: str | None = None


class SentencePayload(BaseModel):
	text: str
	glosses: list[WordGloss]


class StoryPayload(BaseModel):
	title: str
	target_lang: str
	native_lang: str
	sentences: list[SentencePayload]
```

- `build_chat_model(settings)` in `backend/chains.py` builds the chat model with `init_chat_model(settings.chat_model, model_provider="openai", base_url=settings.ai_url, api_key=settings.ai_key, timeout=settings.llm_timeout)`. Construction makes no server request; the OpenAI-compatible provider keeps the app local-first while `chat_model` names only the server-side model (e.g. `gemma4`).
- Glosses are matched per sentence by normalized surface form (`WordGloss.normalized_surface`: `lower()`, surrounding punctuation stripped with `string.punctuation`), not through a global `dict[str, WordGloss]`: the same surface may carry different meanings in different sentences, and punctuation-attached tokens must still match. When the model splits an attached prefix into its own gloss (`pre` + `fix` for `prefix`), `resolve_gloss` merges the shortest contiguous window of glosses whose normalized surfaces tile the token, independent of the model's gloss order, and any token still unmatched is re-glossed with the contextual lookup before the story is saved.
- The reader tokenizes `text` itself; it never assumes the LLM's tokenization matches its own.
- On a miss (unmapped inflection, punctuation, homograph), the fallback runs a contextual lookup with the full sentence: `prompt | chat_model.with_structured_output(WordGloss)`.
- Uploaded stories are split into sentences on newlines and after `.`, `!` or `?`, except after common abbreviations such as `Mr.` or `Dr.`.
- Plain chains have no built-in retry for malformed structured output, so the fallback wraps the call in `try/except` with one retry, then reports failure in the UI instead of crashing.
- Results are cached in SQLite keyed by `(target_lang, native_lang, token, hash(chat_model + prompt version + sentence_context))`; a changed model or prompt misses the cache, and the cache is only used when glossing generated or uploaded stories.
- In the web app, `/api/select` (a sync `def`, so FastAPI runs it in a threadpool) only reads the glosses stored with the story and returns the gloss, lookup links, and error text as JSON; on a miss it still returns the word and sentence lookup links alongside an error message, and the React inspector shows a loading state while the request runs.
- Prompt inputs use human-readable language names resolved with `langcodes` (`es` -> `Spanish`); config, SQLite, cache keys, and `StoryPayload` keep the raw language codes.

### 2. Interactive Web Rendering (FastAPI + React)

- **Main pane:** the landing page shows a menu with Stories and Words links; opening Stories mounts the reader, which renders the story from `/api/story` as word spans. Clicking a word selects it. The story state is `idle` when there is no story and nothing is generating (the pane shows an empty message), `generating` only while a generation or glossing thread runs, `error` when it failed, and `ready` when a story is available.
- **Words mode:** the Words menu item mounts a round view that fetches `/api/words/round`. It shows "Round N", the sentence with the goal token replaced by an underline, and the six shuffled option buttons. A wrong pick shows negative feedback and disables that button; a correct pick fills the blank with the answer, replaces the positive feedback with the answer's contextual translation, pronunciation, and an external lookup link on the word (the word alone as a link when its gloss is missing), disables all options, and after 5000 ms loads and increments to the next round. Loading shows a message, fetch failures show an alert with Retry, stale responses are ignored, and unmounting clears the pending timer and ignores late responses.
- **Cursor:** `left`/`right` arrows (also `n`/`p`) move word by word, wrapping at the ends; `Escape` clears the selection.
- **Inspector sidebar:** shows `lemma`, contextual `translation`, `pos`, and `pronunciation`. Selecting a word posts to `/api/select`, and the inspector renders the JSON response.
- **Sentence audio in the Inspector:** when the select response has both a gloss and an `audio_url`, the Inspector shows a `Listen sentence` / `Pause sentence` button backed by one hidden `<audio>` element whose `src` is `audio_url`, so the browser fetches the clip with the `GET /api/audio` cache header. The button is disabled and `aria-busy` while playback starts, switching the selection or unmounting pauses and resets the element, and a media error shows `Could not play audio.` inline in a `role="alert"` message until the next play attempt. The control is hidden in idle, lookup-error, glossary-missing, null-audio, Words, and Translation-practice states.
- Word highlighting is driven by the selected word in the browser so the reader and inspector stay in sync.
- **New story:** a topic input next to the button lets the learner describe the next story; the topic is posted to `/api/story/regenerate` and passed to `generate_story`, and an empty topic falls back to an everyday situation. `GET /api/story` is read-only: when the initial state is idle and no story is stored, the frontend starts generation with that POST.
- **Story picker:** a dropdown above the reader lists every saved story (title plus timestamp) from the `stories` list in `/api/story`. Choosing one renders it, and a confirmed Remove button deletes the story on screen, then shows the newest remaining story or starts generating when none is left. The picker stays in sync after generation, upload, selection, and deletion. Word lookups carry the displayed story's id, so reading an older story still shows its own glosses.
- **Theme:** the stylesheet follows the desktop color scheme with `prefers-color-scheme`: a light palette is the default and a dark palette overrides the same CSS custom properties; `color-scheme: light dark` keeps native controls in sync. No toggle or theme JavaScript.
- **Translation practice:** below the story, a textarea takes the learner's translation of the whole story and a `Check` button posts it to `/api/translation/check`. Clicking `Check` clears the previous feedback immediately. The route loads the displayed story (by id, or the latest) and asks the chat model for a verdict and a list of corrections (original, corrected, one-sentence explanation), rendered below the button. The panel is not persisted.
- **Words rounds:** `GET /api/words/round` picks a random playable story, sentence, and non-punctuation goal token and returns the sentence tokens, goal index, direction, and six shuffled options: the answer plus five distinct gloss-cache distractors for the story's language pair. It returns `404` when no playable story exists and `409` when fewer than five distractors are available.

### 3. Persistence (SQLite)

```sql
CREATE TABLE stories (
	id INTEGER PRIMARY KEY,
	title TEXT NOT NULL,
	target_lang TEXT NOT NULL,
	native_lang TEXT NOT NULL,
	payload_json TEXT NOT NULL,
	created_at TEXT NOT NULL
);

CREATE TABLE glosses (
	target_lang TEXT NOT NULL,
	native_lang TEXT NOT NULL,
	token TEXT NOT NULL,
	context_hash TEXT NOT NULL,
	lemma TEXT NOT NULL,
	translation TEXT NOT NULL,
	pos TEXT NOT NULL,
	PRIMARY KEY (target_lang, native_lang, token, context_hash)
);

CREATE TABLE profiles (
	id INTEGER PRIMARY KEY,
	name TEXT NOT NULL UNIQUE,
	is_active INTEGER NOT NULL DEFAULT 0 CHECK (is_active IN (0, 1)),
	target_lang TEXT NOT NULL,
	native_lang TEXT NOT NULL,
	direction TEXT NOT NULL,
	level TEXT NOT NULL,
	lookup_url TEXT NOT NULL,
	chat_model TEXT NOT NULL,
	ai_url TEXT NOT NULL,
	ai_key TEXT NOT NULL,
	llm_timeout REAL NOT NULL,
	voice TEXT NOT NULL DEFAULT 'default'
);

CREATE UNIQUE INDEX profiles_single_active ON profiles (is_active) WHERE is_active = 1;

CREATE TABLE audio (
	story_id INTEGER NOT NULL,
	sentence_index INTEGER NOT NULL,
	ogg BLOB NOT NULL,
	PRIMARY KEY (story_id, sentence_index)
);
```

Migrations are a `PRAGMA user_version` check when the database opens: version 0 creates the stories and glosses tables (version 1), version 2 adds `profiles`, version 3 adds `profiles.voice` (`TEXT NOT NULL DEFAULT 'default'`) so existing profiles get `"default"`, and version 4 adds the `audio` table. The database exposes the version it migrated from so startup can import the legacy configuration exactly once.

`Database.save_story(story)` stores `StoryPayload.model_dump_json()` with the title, both languages, and a UTC timestamp and returns the new story id; `Database.latest_story()` returns the newest row as `StoryPayload | None`, so a generated story can be reloaded on the next launch. `Database.list_stories()` returns id/title/created_at summaries newest first, `Database.get_story(story_id)` loads one saved payload, and `Database.delete_story(story_id)` removes the story and its audio rows.

`Database.put_gloss(target_lang, native_lang, token, context_hash, gloss)` upserts a `WordGloss` into the `glosses` table (`INSERT OR REPLACE`); `Database.get_gloss(...)` returns the cached `WordGloss | None` for the same key, so a fallback contextual lookup is not repeated for the same word in the same sentence context. The surface is reconstructed from the token and `pronunciation` is not persisted (there is no column for it).

Sentence audio is synthesized once per sentence when a story is generated or uploaded: both `StoryGenerator._generate` and `StoryGenerator._gloss` call `tts --write <file.ogg> <text> <lang> <voice>` (using the active profile's `target_lang` and `voice`) after glossing and before marking the story ready, then store the bytes with `Database.put_audio(story_id, sentence_index, ogg)` keyed by `(story_id, sentence_index)` so audio is never shared across stories. `Database.get_audio(...)` reads a clip; `GET /api/audio?story_id=<id>&sentence=<index>` returns it as `audio/ogg` with `Cache-Control: public, max-age=31536000, immutable`, and returns `404` when the story, sentence index, or audio row is missing. Audio is never synthesized lazily on request: a `tts` failure is logged and that sentence is skipped, and `SelectResponse.audio_url` is set only when an audio row already exists. Language and voice are not stored in the `audio` table.

### 4. Configuration

- Profiles live in the `profiles` table of the SQLite database at `TUTOR_DB_PATH` (default `~/.local/share/tutor/tutor.db`); the active profile supplies every `Settings` field except `db_path`.
- The Profiles page (React, backed by `/api/profiles`) lists, creates, edits, activates, and deletes profiles. The add/edit form replaces the list while it is open. Activating switches the single active row, and `SettingsStore` refreshes after every mutation so the API reads the new settings without a restart.
- On the first migration from a pre-profile database, `~/.config/tutor/config.toml` plus the legacy `TUTOR_*`, `AI_API_URL`, and `AI_API_KEY` environment variables are imported once into a `Default` profile; afterwards they are ignored and the legacy file is left untouched.
- Keys: `target_lang`, `native_lang`, `direction`, `level`, `lookup_url`, `chat_model`, `voice`, `ai_url`, `ai_key`, `llm_timeout` (stored per profile; `db_path` comes from `TUTOR_DB_PATH`).
- `direction` is `ltr` (default) or `rtl`; it sets the `dir` attribute on the story title and reader only, and any other value raises `ValueError` when the profile is validated.
- `level` is one of `beginner`, `intermediate`, `advanced`, `proficient`, `fluent` (default `intermediate`); it sets the difficulty of generated stories, and any other value raises `ValueError`.
- `lookup_url` is a URL template for the inspector lookup links: `{word}` is replaced with the URL-encoded selected word (word heading) or the whole sentence (sentence link below the gloss details), an empty value hides both links, and any other braces stay literal. It defaults to `https://translate.google.com/?sl=auto&tl=en&op=translate&text={word}`.
- `llm_timeout` (seconds, default `300`) is the per-request timeout passed to the chat model; the retry deadline for glossing and translation checking is twice that value. It must be a positive number, and an invalid value raises `ValueError`.
- `~` is expanded in `db_path` after loading.
- `chat_model` defaults to `gemma4`; `ai_url` and `ai_key` default to empty and must be filled in a profile.
- `voice` (default `"default"`) is a plain string passed to the `tts` command for sentence audio; it is trimmed on load/save and must not be blank, otherwise `ValueError` is raised (the API returns `422`). It is not validated against a fixed list of voice names.
- The API key (`ai_key`) is the only secret: it is stored in the SQLite database, excluded from the `Settings` and `Profile` reprs, and never returned by the API (responses report `has_key`). The database file should stay user-readable only.
- `ai_url` and `ai_key` are not validated at startup: endpoints that need them return `400` with a clear message while the active profile is missing either.

### 5. Error Handling

- LLM failure → the story area shows an error with a retry button and the inspector shows lookup errors; the app keeps running.
- LLM errors are logged with their traceback. Lookup and translation retry once after a short backoff, except for non-retryable HTTP statuses such as 404.
- Sentence audio (`tts`) failures are logged and skipped per sentence, so story generation and upload still succeed and the remaining sentences keep their audio.
- Regenerate and upload answer `409 Conflict` while a generation is already running instead of silently dropping the topic or story.
- API mutations reject bodies over 64 KiB with `413`, a topic over 500 chars or a translation over 20 000 chars with `422`.
- Uploads are read in chunks and capped at 32 KiB of text (`413` when larger); wrong extension, invalid UTF-8 and empty files return a distinct upload error instead of a generic one.
- The server only answers to the `127.0.0.1` and `localhost` Host names, and mutations reject an `Origin` header from a non-loopback origin.
- SQLite errors are logged; a corrupt cache can be deleted and rebuilt. A database file that cannot be initialized raises at construction instead of continuing with a broken connection.

---

## Testing

- **Framework:** `pytest` as a dev dependency in `[dependency-groups].dev`, with `pytest-asyncio` for async web tests. Run the suite with `uv run pytest`.
- **Every feature ships tests:** a task is not complete until its test file passes. Tasks with manual verification still require the automated tests listed in their `Tests` section.
- **Isolated and fast:** LLM calls are mocked or faked. The suite needs no network and no model server.
- **Fixtures:** SQLite tests use a temporary database from pytest's `tmp_path`; configuration tests isolate `HOME` and `TUTOR_*` variables with `monkeypatch`.
- **UI:** FastAPI routes and the JSON API are exercised with `httpx`/`TestClient`; the React components with Vitest and Testing Library.
- **Required checks for every task:** `uv run pytest`, `uv run ruff check .`, `uv run ruff format --check .`, and `uv run pyright .`.

## Module Layout

```text
backend/
├── __init__.py
├── __main__.py      # python -m backend
├── config.py        # DB-backed settings and the one-time legacy import
├── audio.py         # tts sentence synthesis helper
├── chains.py        # LangChain story generator & fallback word translator
├── schemas.py       # Pydantic models for structured LLM output
├── text.py          # Tokenization & normalization helpers
├── db.py            # SQLite persistence (profiles, stories, glosses, audio)
└── web/
    ├── __init__.py
    ├── app.py       # FastAPI app factory + tutor entry point
    ├── api.py       # JSON API (`/api/story`, `/api/select`, `/api/translation/check`, `/api/story/regenerate`, `/api/story/upload`, `/api/story/delete`, `/api/audio`, `/api/words/round`, `/api/profiles`)
    ├── service.py   # Story lookup and gloss matching for the web routes
    └── static/
        └── react/       # built Vite output (gitignored), served at /
frontend/              # Vite + React + TypeScript source (built into backend/web/static/react/; per-component CSS Modules with shared theme/base styles in src/index.css)

tests/               # unit and web tests
├── __init__.py
├── conftest.py      # shared fixtures (temporary Database)
├── test_package.py
├── test_config.py
├── test_audio.py
├── test_schemas.py
├── test_text.py
├── test_db.py
├── test_chains.py
└── web/
    ├── __init__.py
    ├── conftest.py
    ├── test_api_mutations.py
    ├── test_api_read.py
    ├── test_app.py
    ├── test_audio.py
    ├── test_gloss_lookup.py
    ├── test_profiles_api.py
    ├── test_profiles_flow.py
    ├── test_react_shell.py
    ├── test_selection.py
    ├── test_story_flow.py
    ├── test_story_page.py
    ├── test_story_upload.py
    └── test_words_round.py
```

## Dependencies & Entry Point

- `pyproject.toml` dependencies: `langchain`, `langchain-core`, `langchain-openai` (default provider), `pydantic`, `langcodes[data]`.
- Web dependencies: `fastapi`, `uvicorn`, `python-multipart` (file uploads). The frontend is built with `pnpm` from `frontend/` (React, Vite, TypeScript).
- Dev dependencies (`[dependency-groups].dev`): `pytest`, `pytest-asyncio`, `httpx` (FastAPI test client).
- `[project.scripts]` → `tutor = "backend.web.app:main"` (plus `python -m backend` via `__main__.py`); `tutor-web = "backend.web.app:main"` is an alias that launches the browser frontend with Uvicorn.
- `requires-python = ">=3.15"` stays as configured.

## Relevant Links

- [LangChain Structured Output Docs](https://docs.langchain.com/oss/python/langchain/structured-output)
- [FastAPI](https://fastapi.tiangolo.com/)
- [React](https://react.dev/)
- [Vite](https://vite.dev/)
