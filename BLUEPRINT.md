# Blueprint: Tutor

> **Status:** Complete.

## 1. Features

Tutor's user-facing capabilities at a glance:

| Feature              | What it does                                                                                                                                                                                             |
| -------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Profiles             | Manage multiple settings profiles (target/native language, direction, level, lookup URL, chat model/URL, encrypted API key, timeout, voice); activate one and changes apply immediately without restart. |
| Story generation     | Generate a short story from a topic for the active profile's languages and level; background job glosses every word, synthesizes sentence audio, and reports progress/errors for retry.                  |
| Story upload         | Import a `.txt` story (UTF-8, ≤32 KiB, ≤100 new words), titled from the filename; background job glosses it and synthesizes audio.                                                                       |
| Story library        | Save stories per language pair, list newest first, switch stories with a picker, and remove a story (cascade-deletes sentences, words, and audio).                                                       |
| Reader               | Read stories sentence-by-sentence with selectable words, keyboard navigation (`Arrow`/`n`/`p`/`Escape`), RTL/LTR direction, and light/dark theme.                                                        |
| Word inspector       | Show the selected word's gloss (translation, lemma, POS, pronunciation), resolve merged/prefixed-word glosses, link word and sentence to the configured lookup URL, and play sentence audio.             |
| Sentence audio       | Synthesize each sentence once with the local `tts` CLI when a story is created; play stored `.ogg` audio in the inspector (never synthesized on demand).                                                 |
| Translation practice | User types a translation of the displayed story; the chat model returns a verdict and a list of corrections.                                                                                             |
| Words quiz           | Fill-in-the-blank rounds from random saved-story sentences with 6 options (answer + 5 cached-gloss distractors), immediate right/wrong feedback, and auto-advance after a correct answer.                |
| Gloss cache          | Cache per-word glosses by language pair, token, model+prompt version, and sentence context; reused during generation/glossing and to build Words distractors.                                            |
| Landing & navigation | Landing page links to Stories, Words, and Profiles; a home button returns from any view.                                                                                                                 |
| Local safeguards     | Loopback-only server, Host/Origin checks, request/upload size limits, SQLite WAL/busy timeout, API key encryption at rest, and non-blocking TTS failures.                                                |

## 2. Purpose & Scope

Tutor is a local-first web app for learning a language through short stories.

- **What it does:** Generates or imports short stories in a target language, pre-glosses every word into the learner's native language, provides word-by-word reading with an inspector (gloss, lookup links, sentence audio), checks free-form translations, and runs a "Words" fill-in-the-blank quiz from saved stories.
- **Target environment:** Single local user on one machine, no accounts or multi-user support. Python >= 3.15 backend (FastAPI + uvicorn), React 19 + TypeScript (Vite) frontend built into `backend/web/static/react/`. Serves only on `127.0.0.1:33733`. Uses an OpenAI-compatible chat endpoint and a local `tts` CLI.
- **Must-Keep:**
   - Profiles stored in SQLite; active profile changes apply without restart; API key never returned and encrypted at rest.
   - Story generation (topic + level + language pair), `.txt` story upload, pre-glossing of every word.
   - Gloss cache keyed by language pair, token, model+prompt version, and sentence context.
   - Word inspector with exact and prefixed-word gloss resolution, lookup links, and pre-synthesized sentence audio.
   - Translation feedback (verdict + corrections).
   - Words quiz from saved story sentences and cached gloss distractors.
   - Loopback-only server, Host/Origin guards, request/upload size limits, SQLite WAL + busy timeout.
- **Out of Scope / Drop:** Textual TUI, HTMX/Jinja UI, `config.toml` and legacy env config import, lazy on-demand audio synthesis, OS keyring integration, multi-user/accounts/auth.

## 3. Architecture Overview

A React single-page app talks to a loopback FastAPI server; the backend reads/writes one SQLite file and calls an OpenAI-compatible LLM endpoint plus the local `tts` CLI.

### Component map

```mermaid
flowchart LR
    subgraph Browser["Browser — React 19 + TypeScript"]
        UI["App views: Landing / Stories / Words / Profiles"]
        Client["api.ts — fetch + response validation"]
        UI --> Client
    end

    subgraph Backend["FastAPI backend — 127.0.0.1:33733"]
        App["web/app.py — static files, Host guard"]
        Routes["web/api.py — JSON routes, Origin/size guards"]
        Service["web/service.py — story job, glossing, uploads"]
        Chains["chains.py — prompts, LLM calls, retry/deadline"]
        Domain["text.py + schemas.py"]
        Config["config.py + crypto.py — Settings, key encryption"]
        DB["db.py — Database context manager"]
        Audio["audio.py — tts subprocess"]
        App --> Routes
        Routes --> Service
        Routes --> DB
        Routes --> Config
        Service --> Chains
        Service --> Domain
        Service --> DB
        Service --> Audio
        Chains --> Config
        DB --> Config
    end

    SQLite[("SQLite tutor2.db")]
    TTS["local tts CLI"]
    LLM["OpenAI-compatible chat endpoint"]

    Client -->|"HTTP /api"| App
    DB <--> SQLite
    Audio --> TTS
    Chains --> LLM
```

### Stack

- **Current stack:**
   - Backend: FastAPI, Pydantic v2, `sqlite3` stdlib, LangChain (`init_chat_model` + `with_structured_output`), `langcodes`, `python-multipart`.
   - Frontend: React 19 (React Compiler), TypeScript strict, Vite, CSS Modules, Vitest + Testing Library, ESLint with jsx-a11y.
   - Persistence: one SQLite file at `TUTOR_DB_PATH` (default `~/.local/share/tutor/tutor2.db`), audio as SQLite BLOBs, external `tts` CLI.
- **Proposed clean stack:** Keep the same stack; add `cryptography` for Fernet key encryption, replace per-helper DB connections with one `Database` context manager, and use the normalized schema described in §4.
- **Clean cut:** No migration from the old project's database (start with a fresh `tutor2.db`), no legacy config/plaintext-key migration, no compatibility shims for old endpoints or payloads.

### Module responsibilities

- **Backend**
   - `backend/config.py` — `Settings` model/validation, `SettingsStore` holder.
   - `backend/crypto.py` — tiny Fernet encrypt/decrypt helper using a sibling key file.
   - `backend/db.py` — one `Database` context manager (open/close/commit in one place), migrations, CRUD for normalized tables.
   - `backend/schemas.py` — Pydantic models for LLM structured output and API payloads.
   - `backend/text.py` — tokenization, normalization, sentence splitting.
   - `backend/chains.py` — prompts, cached chat model, LLM calls, gloss cache key/lookup.
   - `backend/audio.py` — `tts` subprocess synthesis.
   - `backend/web/service.py` — single background story job, glossing pipeline, upload handling.
   - `backend/web/api.py` — JSON routes + safety dependencies.
   - `backend/web/app.py` — app factory, static serving, Host allowlist, entry point.
- **Frontend**
   - `frontend/src/api.ts` — typed fetch wrappers + response validation.
   - `frontend/src/App.tsx` + `components/*` + `hooks/*` — landing, stories (reader/inspector/translation), words, profiles; polling and stale-response guard.

### Dependency direction

UI → `api.ts` → HTTP API → service/domain (`service.py`, `chains.py`, `text.py`, `schemas.py`) → persistence (`db.py`, `audio.py`, `config.py`, `crypto.py`).

## 4. Core Data Models & Persistence

One SQLite database stores normalized stories (`stories → sentences → words`), per-sentence audio BLOBs, profiles, and a gloss lookup cache. WAL mode, `busy_timeout=5000`, `PRAGMA foreign_keys = ON`, `PRAGMA user_version` migrations.

### Entity-relationship diagram

```mermaid
erDiagram
    STORIES ||--o{ SENTENCES : contains
    SENTENCES ||--o{ WORDS : has
    SENTENCES ||--o| AUDIO : "has audio"

    STORIES {
        integer id PK
        text title
        text target_lang
        text native_lang
        text created_at
    }
    SENTENCES {
        integer id PK
        integer story_id FK
        integer position
        text text
    }
    WORDS {
        integer id PK
        integer sentence_id FK
        integer position
        text surface
        text normalized
        text lemma "nullable"
        text translation "nullable"
        text pos "nullable"
        text pronunciation "nullable"
    }
    AUDIO {
        integer sentence_id PK
        blob ogg
    }
    GLOSSES {
        text target_lang PK
        text native_lang PK
        text token PK
        text context_hash PK
        text lemma
        text translation
        text pos
        text pronunciation
    }
    PROFILES {
        integer id PK
        text name
        integer is_active
        text target_lang
        text native_lang
        text direction
        text level
        text lookup_url
        text chat_model
        text ai_url
        text ai_key
        real llm_timeout
        text voice
    }
```

`GLOSSES` (lookup cache) and `PROFILES` are independent of the story hierarchy; stories carry their own language pair and no profile FK.

### Tables & constraints

| Table       | Columns / PK                                                                                                                                                        | Notes                                                                                                                                                                           |
| ----------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `stories`   | `id` PK, `title`, `target_lang`, `native_lang`, `created_at`                                                                                                        | Index `(target_lang, native_lang, id DESC)`.                                                                                                                                    |
| `sentences` | `id` PK, `story_id` FK → `stories` ON DELETE CASCADE, `position`, `text`                                                                                            | `UNIQUE (story_id, position)`; 0-based order.                                                                                                                                   |
| `words`     | `id` PK, `sentence_id` FK → `sentences` ON DELETE CASCADE, `position`, `surface`, `normalized`, nullable `lemma`, `translation`, `pos`, `pronunciation`             | One row per token in reading order; `UNIQUE (sentence_id, position)`. NULL gloss columns mean no gloss resolved. Merged/prefixed-word gloss is stored on the resolved word row. |
| `glosses`   | PK `(target_lang, native_lang, token, context_hash)`, `lemma`, `translation`, `pos`, `pronunciation`                                                                | Pure lookup cache. `context_hash = sha256("{chat_model}:{sha256(gloss prompts)[:16]}\n{sentence}")`. Stores raw token; keep `pronunciation`.                                    |
| `profiles`  | `id` PK, `name` UNIQUE, `is_active` 0/1, `target_lang`, `native_lang`, `direction`, `level`, `lookup_url`, `chat_model`, `ai_url`, `ai_key`, `llm_timeout`, `voice` | Partial unique index enforces at most one active row.                                                                                                                           |
| `audio`     | `sentence_id` PK FK → `sentences` ON DELETE CASCADE, `ogg` BLOB                                                                                                     | One `.ogg` per sentence; deleted with story.                                                                                                                                    |

### Storage rules

- Tokenization happens once when a story is saved; `words` rows are the display/selection unit (reader joins surfaces with single spaces).
- Story glosses are frozen on `words`; `glosses` is disposable cache, populated only during story generation/glossing (also supplies Words distractors).
- `words.normalized` = lowercase + NFC + strip leading/trailing Unicode punctuation.
- **API key encryption (simple):** `profiles.ai_key` stores `enc:v1:` + Fernet token. Master key is auto-generated on first run in a sibling file derived from the DB filename (`<db_dir>/<db_stem>.key`, so `~/.local/share/tutor/tutor2.key` for the default DB, mode `0600`) and loaded by `backend/crypto.py`. Protects DB copies/backups, not local-user compromise. Empty value = no key. Fresh DB only: no plaintext-key migration.
- No `config.toml` and no legacy env import: profiles are created with defaults on a fresh database; any old TOML/env config is ignored.
- Single local user: no user/account tables or auth; deleting the active profile activates an existing `Default` profile or creates one.
- Fresh database only: `PRAGMA user_version` is kept for future schema changes, but there is no `payload_json` story migration and no old-DB migration path.

### Domain models

Pydantic models in `schemas.py` are used for LLM structured output and API payloads (persistence is via the tables above):

- `WordGloss`: `surface`, `lemma`, `translation`, `pos`, optional `pronunciation`; normalized surface = lowercase + NFC + strip leading/trailing Unicode punctuation.
- `SentencePayload`: `text`, `glosses: list[WordGloss]`.
- `StoryPayload`: `title`, `target_lang`, `native_lang`, `sentences`.
- `TranslationFeedback`: `verdict`, `corrections[]` (`original`, `corrected`, `explanation`).

### Invariants

- **Sentence splitting:** split on newlines and `[.!?]\s+`, re-join after abbreviations (`mr`, `mrs`, `ms`, `dr`, `prof`, `sr`, `jr`, `st`, `vs`, `e.g`, `i.e`). Tokenization is whitespace split.
- **Multi-word gloss resolution:** exact normalized match, else shortest contiguous window (≥2 glosses) whose normalized surfaces concatenate to the normalized token, in order; merged gloss joins translations with spaces and takes lemma/pos/pronunciation of the last part.
- **Profile defaults:** `target_lang=es`, `native_lang=en`, `direction=ltr` (`ltr|rtl`), `level=intermediate` (`beginner|intermediate|advanced|proficient|fluent`), `lookup_url=https://translate.google.com/?sl=auto&tl=en&op=translate&text={word}`, `chat_model=gemma4`, `voice=default` (trimmed, non-blank), `ai_url=""`, `ai_key=""` (not in repr), `llm_timeout=300.0` (>0), `db_path=~/.local/share/tutor/tutor2.db`. Missing settings fields in a profile payload fall back to these defaults (name is required; `ai_key` is optional).

## 5. Interfaces & Contracts

A single uvicorn server serves the React build and a JSON API under `/api`; all errors use HTTP status + `detail`, and the frontend owns UI copy.

### Entry points & configuration

- `uv run tutor` / `uv run tutor-web` / `uv run python -m backend` → uvicorn on `127.0.0.1:33733`.
- Env: only `TUTOR_DB_PATH`.
- Frontend build: `pnpm -C frontend install && pnpm -C frontend run build` → `backend/web/static/react/`.

### HTTP API

#### Shared rules

- Host middleware allows only `127.0.0.1`/`localhost` (apply in app factory so tests cover it).
- Non-GET/HEAD/OPTIONS requests with an `Origin` header must be loopback.
- Declared `Content-Length` > 64 KiB → 413.
- Errors are HTTP status + `detail`; no UI strings in success payloads.

#### Stories & reader

- `GET /api/story` (`?story_id=`) → `{state: idle|ready|generating|error, direction, target_lang, native_lang, selected_story_id, stories[], story|null}`. `story` = `{id, title, target_lang, native_lang, sentences: [{index, text, tokens[]}]}`. Stories list always filtered by active language pair; requesting a `story_id` outside the active pair or missing → 404.
- `POST /api/select` `{sentence, token, story_id?}` → `{gloss|null, word_text, sentence_text, lookup_link|null, sentence_lookup_link|null, direction, audio_url|null}`. 404 for missing story/sentence/word; no LLM call; missing gloss is `gloss: null`. `audio_url` = `/api/audio/{sentence_id}` only if stored.
- `POST /api/story/regenerate` `{topic? ≤ 500 chars}` → `StoryStateResponse` with `state="generating"`; 409 if a job is running; default topic "an everyday situation"; requires AI settings.
- `POST /api/story/upload` multipart `story_file` → `StoryStateResponse` with `state="generating"`. Requires AI settings. Validation via HTTP errors with detail: non-`.txt` / invalid UTF-8 / empty → 400, file > 32 KiB or > 100 new words → 413. UTF-8 BOM allowed; title = filename stem or "Uploaded story"; starts background glossing (409 if busy).
- `POST /api/story/delete` `{story_id}` → `StoryStateResponse`; deletes story/sentences/words/audio via cascade, reloads latest filtered story; if none remains returns `state="idle"`, `story=null` (no auto-generation).
- `GET /api/audio/{sentence_id}` → `audio/ogg`, 404 if missing, `Cache-Control: public, max-age=31536000, immutable`; never synthesizes.

#### Translation

- `POST /api/translation/check` `{translation ≤ 20000 chars, story_id?}` → `{feedback}`. Empty translation → 422; missing AI config → 400; LLM failure → 502. Requires AI settings.

#### Words

- `GET /api/words/round` → `{story_id, story_title, direction, sentence_tokens[], goal_index, options[6], answer, gloss, lookup_link|null}`. Random playable story/sentence/word in active language pair; playable means the sentence has at least one word with a stored gloss, and the goal word has a stored gloss; 5 distinct distractor tokens from gloss cache excluding normalized answer; 404 no playable story, 409 not enough glosses. Quiz checked client-side.

#### Profiles

- `GET /api/profiles` → `ProfileResponse[]` (`id`, `name`, `is_active`, settings fields, `has_key`; never `ai_key`).
- `POST /api/profiles` body = profile (`name` + settings; missing settings fields use the profile defaults, `ai_key` optional; empty means none) → 201; first profile becomes active. 409 duplicate name (UNIQUE constraint), 422 validation.
- `PUT /api/profiles/{id}` same body (missing settings fields use defaults); empty/omitted `ai_key` keeps existing key. 404/409/422.
- `DELETE /api/profiles/{id}` → remaining `ProfileResponse[]`; deleting active reseeds/activates `Default`.
- `POST /api/profiles/{id}/activate` → activated profile; running job keeps settings captured at start.

### UI / navigation

#### Views

- Landing page → Stories, Words, Profiles; `HomeFab` returns to landing.
- Stories: header with language pair, `.txt` upload, topic + New story, saved-story select + Remove (confirm). States: loading, generating, error + "Try again", inline upload error, empty state instructing the user to press **New story** or upload a story, or story with title, reader, inspector, translation practice.
- Profiles: list with active badge + details; add/edit form (all fields, password input for key, placeholder "Leave empty to keep the current key." on edit); delete with inline confirm; Activate button; errors shown.
- Theme follows OS light/dark; `direction` applied to title, reader, inspector word, Words sentence/options.

#### Reader & inspector

- Reader: click/tap or Enter/Space selects word; Arrow keys or `n`/`p` cycle across story; `Escape` clears; ignore shortcuts in form fields; `aria-pressed` on selection.
- Inspector: idle "Select a word"; gloss/null shows word + sentence (with lookup links), "(no pronunciation)", translation/lemma/POS/pronunciation when present; "Could not look up this word." when gloss null; "Listen sentence" toggle with play/pause/error when `audio_url` exists.
- `{word}` in `lookup_url` replaced by URL-encoded word/sentence (`""` hides links).

#### Translation & Words

- Translation practice: textarea + Check; shows verdict/corrections or inline error; clears old result on new check/story switch; ignores stale responses.
- Words: round counter, one blanked word, 6 options; wrong option disabled with "Not quite. Try again."; correct fills blank, shows answer lookup link + translation/pronunciation, auto-advances after 5s; retry on load error.

#### Loading & polling

- Poll `GET /api/story` every 2s while generating; first Stories load only fetches state (never auto-generates); ignore stale responses.

## 6. Key Workflows & Business Rules

Primary flows, ordered by use. Each trace includes non-obvious failure/edge behavior.

1. **Startup:** resolve DB path from `TUTOR_DB_PATH`; migrate schema; generate/load encryption key file; ensure an active profile (seed `Default` with defaults if none); `SettingsStore` holds active settings and refreshes after profile mutations.
2. **Story generation:** validate AI settings and not busy → start one daemon thread capturing active settings → structured LLM story (2 attempts, 1s backoff, 2× `llm_timeout` deadline) → gloss every token (reuse sentence glosses/in-run cache keyed by `(context_hash, normalized token)`/DB cache; LLM fallback 2 attempts, 1s backoff, 2× `llm_timeout` deadline; persist resolved gloss per word + cache entries) → save stories/sentences/words → synthesize each sentence sequentially with `tts --write <file> <text> <lang> <voice>` (30s timeout, failures skipped) → store audio → set status `ready`/`error`.
3. **Story upload:** validate file/UTF-8/size/new-word cap (new word = distinct normalized token with no resolvable gloss) → build unglossed story (split sentences, token rows) → background gloss/save/audio as above.
4. **Gloss cache:** lookup by `(target_lang, native_lang, raw token, context_hash)`; on miss call structured LLM gloss with sentence context, retry as above, cache result.
5. **Word selection:** read stored `words` rows and audio existence; compute lookup links; no LLM call.
6. **Translation check:** trim input (empty → 422), structured LLM with story text + translation, 2 retry attempts; failure → 502; success → verdict + corrections.
7. **Words round:** pick random playable story/sentence/goal word from normalized rows where the goal word has a stored gloss; select 5 distinct cached gloss tokens excluding normalized answer; shuffle 6 options; include stored word gloss + lookup link.
8. **Profiles:** validate full settings via one Pydantic settings model (422); encrypted key write-only (`has_key`); activation keeps single active row; refresh settings immediately; delete active reseeds `Default`.
9. **Story deletion:** cascade delete; reload latest story for active language pair; if none, return idle/no story and the UI prompts the user to press **New story** or upload one.
10.   **Audio:** serve stored BLOB by `sentence_id` with immutable cache header.

## 7. Known Pain Points & Rewrite Guidance

Adopt the target design above, avoid the current shortcuts, and keep the rewrite deliberately small.

### Avoid repeating

- `payload_json` story storage → use the normalized schema with cascading FKs.
- Opening a fresh `Database` in every helper with mixed swallow/raise errors → one context-managed `Database` helper and consistent error handling.
- UI copy strings inside API payloads and swallowed HTTP error details → HTTP errors with `detail`, frontend owns copy and displays detail.
- Partial profile merge/`keep_key` logic and duplicated field lists → full profile payload + one Pydantic settings model; rely on UNIQUE for duplicate names; optional empty key on update keeps existing.
- Plaintext `ai_key` → tiny Fernet + `0600` sibling key file; don't cache models in an unbounded dict keyed by the secret (small LRU keyed by non-secret model config, or clear on key change).
- Losing `pronunciation` in gloss cache → include it in `glosses`.
- Host middleware only on server wrapper → apply in app factory so tests exercise it.

### Keep simple (do not over-engineer)

- Single global in-memory generation status + daemon thread is fine for single local user; no job table, no per-profile queues, no job persistence. Reset to idle/no running on restart.
- Sequential audio synthesis inside the job and BLOB storage are fine; no audio queue.
- Client-enforced Words quiz (answer in response) is fine; no server-side answer sessions.
- Content-Length guard + streaming 32 KiB upload cap is enough; no general streaming body parser.
- Hand-written TS interfaces + runtime validation are fine; no generated shared types.

### Strictness & verification

- Keep pyright strict, ruff check/format, pytest (mocked LLM + audio, no network), Vitest + Testing Library, TypeScript strict, ESLint + jsx-a11y, React Compiler.
- Add tests for fresh schema creation and idempotent `user_version` handling, key encryption round-trip, profile validation/409, upload limits, origin/host guards, cache key versioning, stale-response handling.

## 8. Suggested Redevelopment Milestones

Each milestone is a small, independently verifiable vertical slice.

- **M1: Config + DB + key encryption** — normalized fresh schema + `user_version` plumbing, WAL/FK/indexes, Fernet key file (`tutor2.key`) + encryption round-trip, profiles CRUD/active invariant, settings validation, tests. No `config.toml` support, no legacy migration.
- **M2: Text + gloss + LLM** — tokenization/normalization/sentence splitting, per-word gloss resolution (exact + merged), versioned gloss cache with pronunciation, story/gloss/translation LLM calls with retry/deadline, mocked tests.
- **M3: Service + audio** — background generation/glossing, upload validation, sequential `tts` synthesis + audio storage, tests.
- **M4: JSON API** — story state/read, select, regenerate, upload, delete, translation check, audio, words round, profiles, safety guards, API tests.
- **M5: Frontend** — landing, Stories (header/upload/picker, empty-state New story prompt, explicit generation only, polling, reader, inspector, translation), Words, Profiles, theme/direction, component tests.
- **M6: Polish** — static build/manifest, error boundary, full backend + frontend check suites green.

## 9. Open Questions for Review

None. Locked decisions:

- No `config.toml` or legacy config/env import.
- Story generation starts only after pressing **New story**; empty state instructs the user to do so.
- Single local user only.
- Clean cut: fresh database only (`TUTOR_DB_PATH`, default `~/.local/share/tutor/tutor2.db`, key file `<db_stem>.key`); no old-DB, `payload_json`, or plaintext-key migration.
- Profile payloads default missing settings fields to profile defaults; `ai_key` empty/omitted keeps the existing key on update.
- Story generation also retries (same 2-attempt/backoff/deadline policy as gloss and translation calls).
- In-run gloss cache is keyed by `(context_hash, normalized token)`, matching the DB cache; homographs in different sentences are glossed in context.
- Words rounds only choose sentences containing a glossed word and require the goal word to have a stored gloss.
- Story lookups by `story_id` (`GET /api/story`, select, translation check) resolve only within the active language pair (404 otherwise); deleting stories resolves by id regardless of pair.
