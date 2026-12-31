# Show word gloss after correct guess

## Description

In Words mode, a correct pick currently shows the message "Correct!". Replace that positive feedback with information about the guessed word, the way the Stories inspector does when a word is clicked: its contextual translation, its pronunciation, and a lookup link to the external site. The round response must carry this data, so the backend extends `WordsRoundResponse` with the answer's gloss and lookup link, computed at round build time from the selected sentence payload and `settings.lookup_url`.

## Files

- `backend/web/api.py`
- `tests/web/test_words_round.py`
- `frontend/src/api.ts`
- `frontend/src/api.test.ts`
- `frontend/src/components/Words.tsx`
- `frontend/src/components/Words.test.tsx`
- `frontend/src/components/Words.module.css`

## Checklist

- [x] Add nullable `gloss` (`WordGloss`) and `lookup_link` fields to `WordsRoundResponse` and compute them in `build_words_round` using `find_gloss` on the selected sentence payload and `settings.lookup_url.replace("{word}", quote(answer))` (check: `tests/web/test_words_round.py` asserts the gloss is the payload gloss of the answer and the link contains the quoted answer)
- [x] Extend the `WordsRoundResponse` type and strict parser in `api.ts` for the two new nullable fields (check: `api.test.ts` covers a payload with gloss and link, and one with both null)
- [x] In `Words.tsx`, when solved, render the guessed word's translation, pronunciation, and the word as a lookup link in the feedback area instead of "Correct!"; when the gloss is null, render the word only as a lookup link (check: `Words.test.tsx` asserts translation, pronunciation, and link href after a correct click, and the link-only fallback when gloss is null)
- [x] Style the new feedback content with the existing theme variables and tabs/double-quote frontend style (check: `Words.module.css` uses `--accent`, `--border`, `--muted`, `--panel` only)
- [x] Run the checks (check: `uv run pytest tests/web/test_words_round.py -q`, `uv run ruff check .`, `uv run ruff format --check .`, `uv run pyright .`, `pnpm -C frontend run test`, `pnpm -C frontend run typecheck`, `pnpm -C frontend run lint` all exit 0)

## Verification

- Command: `uv run pytest tests/web/test_words_round.py -q && uv run ruff check . && uv run ruff format --check . && uv run pyright . && pnpm -C frontend run test && pnpm -C frontend run typecheck && pnpm -C frontend run lint`
- Expect: `exit 0`
- Manual: run `uv run tutor`, open Words, pick the correct option, confirm the feedback shows the word's translation, pronunciation, and an external lookup link on the word; wrong picks still show "Not quite. Try again."

## Notes

- Do not change the auto-advance delay; that is task 109. Do not change wrong-pick feedback, the blank fill, or option disabling.
- Resolve the gloss from the selected sentence's payload glosses via `find_gloss`, mirroring `/api/select`; do not call an LLM and do not add new persistence. When the gloss is missing, show only the lookup link, following the inspector's missing-gloss behavior (task 045).
- Show only translation, pronunciation, and the lookup link; do not show lemma or pos.
- The answer is already exposed in the round response; this task adds no new secrecy concerns.
- Update the Words mode description in `PLAN.md` when applying.
- Item 1: added `gloss`/`lookup_link` to `WordsRoundResponse`; `build_words_round` now carries the selected `SentencePayload` and resolves the gloss via `find_gloss`, mirroring `/api/select`'s lookup-link guard. `uv run pytest tests/web/test_words_round.py -q` → 10 passed.
- Item 2: `WordsRoundResponse` gained `gloss: WordGlossResponse | null` and `lookup_link: string | null`; the parser requires both as nullable. `pnpm -C frontend run test src/api.test.ts` → 19 passed (full suite deferred to item 3, which updates the Words fixtures).
- Item 3: correct-pick feedback now renders the answer as a lookup link (plain text when `lookup_link` is null) plus translation and pronunciation spans when the gloss exists; gloss-null renders the link only. Null pronunciation shows "(no pronunciation)", mirroring the Inspector. `frontend/src/App.test.tsx` (not in `## Files`) also stubbed a round payload without the new fields; the user approved fixing it, so its fixture gained `gloss`/`lookup_link`. `pnpm -C frontend run test` → 119 passed.- Item 4: `.words-feedback-correct` is now a flex row (`gap: 0.5rem`, `color: var(--accent)`); added `.words-answer` (accent, bold) and `.words-answer-translation`/`.words-answer-pronunciation` (muted, regular). Only `--accent` and `--muted` used. `pnpm -C frontend run test` → 119 passed.
- Item 5: updated the Words mode description in `PLAN.md` to mention the gloss feedback. Full verification command exited 0: pytest 10 passed, ruff check/format clean, pyright 0 errors, frontend 119 tests passed, tsc and eslint clean.
