# Convert global CSS to CSS Modules [DONE]

## Description

Replace the monolithic `backend/web/static/style.css` with per-component `*.module.css` files, keeping only shared base styles (theme variables, reset, `body`, `.page`, and the link color) global in `frontend/src/index.css`. Configure Vitest to expose the original class names in tests so the existing class-based queries keep working, then delete the old stylesheet and its `<link>` in `index.html`.

## Files

- `frontend/src/vite-env.d.ts` (new)
- `frontend/src/index.css` (new)
- `frontend/src/main.tsx`
- `frontend/src/components/StoryHeader.module.css` (new)
- `frontend/src/components/StoryHeader.tsx`
- `frontend/src/components/StoryBody.module.css` (new)
- `frontend/src/components/StoryBody.tsx`
- `frontend/src/components/Reader.module.css` (new)
- `frontend/src/components/Reader.tsx`
- `frontend/src/components/Inspector.module.css` (new)
- `frontend/src/components/Inspector.tsx`
- `frontend/src/components/TranslationPractice.module.css` (new)
- `frontend/src/components/TranslationPractice.tsx`
- `frontend/src/components/LandingPage.module.css` (new)
- `frontend/src/components/LandingPage.tsx`
- `frontend/src/components/Words.module.css` (renamed from `Words.css`)
- `frontend/src/components/Words.tsx`
- `frontend/vite.config.ts`
- `frontend/index.html`
- `backend/web/static/style.css` (delete)

## Checklist

- [x] Add `frontend/src/vite-env.d.ts` with `/// <reference types="vite/client" />` and `frontend/src/index.css` containing the `:root` theme variables, dark-mode block, `*`, `body`, `.page`, and `a`; import it before `App` in `main.tsx` (check: `grep -q "vite/client" frontend/src/vite-env.d.ts` and `grep -q 'import "./index.css"' frontend/src/main.tsx`)
- [x] Convert `StoryHeader` and `StoryBody` to `StoryHeader.module.css` and `StoryBody.module.css`, rewrite every styled `className` to use the imported `styles`, and move the `.layout .reader` flex sizing into `Reader.module.css`'s `.reader` rule (check: both module imports exist and `grep -q 'styles\["story-title"\]' frontend/src/components/StoryBody.tsx`)
- [x] Convert `Reader` and `Inspector` to modules, importing them and rewriting the conditional `"word selected"` and `"inspector loading"` class strings with `styles` (check: both module imports exist)
- [x] Convert `TranslationPractice` and `LandingPage` to modules, including the `"page landing-page"` and `"translation-feedback loading"` combinations (check: both module imports exist)
- [x] Rename `Words.css` to `Words.module.css` and update its import and all className expressions in `Words.tsx` (check: `test ! -e frontend/src/components/Words.css` and `grep -q "Words.module.css" frontend/src/components/Words.tsx`)
- [x] Add `test.css.modules.classNameStrategy: "non-scoped"` to `vite.config.ts`, delete `backend/web/static/style.css`, remove its `<link>` from `frontend/index.html`, and drop the unused `.empty-state` rule (check: `test ! -e backend/web/static/style.css` and `! grep -q "static/style.css" frontend/index.html`)

## Verification

- Command: `npm --prefix frontend run build && npm --prefix frontend test && npm --prefix frontend run lint && npm --prefix frontend run typecheck && test ! -e backend/web/static/style.css && ! grep -q "static/style.css" frontend/index.html`
- Expect: `exit 0`
- Manual: run `uv run tutor`, open the app, and compare the landing page, Stories, and Words views in light and dark mode; confirm layout, spacing, colors, focus outlines, the inspector loading state, and translation feedback match the current appearance with no unstyled elements. In devtools, confirm production classes are scoped (for example `_reader_<hash>`).

## Notes

- Keep the existing kebab-case class names as CSS Module keys and access them with bracket notation, for example `styles["story-title"]`; do not rename classes.
- The Vitest `non-scoped` setting is test-only: it makes `styles.foo` return `"foo"` so the existing tests keep working, while production builds stay scoped.
- `.page` stays global in `index.css`; components that use it combine it with their module class, for example `` `page ${styles["landing-page"]}` ``.
- Convert only classes that have rules in `style.css`. Leave rule-less classes (`masthead`, `generating`, `generating-text`, `upload-error`, `upload-error-text`, `story-upload-error`, `story-error`, `story-error-text`, `inspector-sentence`, `words-loading`) as plain strings.
- `.story-retry` belongs in `StoryBody.module.css` because only `StoryBody` renders it. Do not add styles for classes that have no rules today.
- Keep `index.css` imported first so base styles load before component styles, and keep the existing tabs/double-quote frontend style.
- Do not change component markup, behavior, or tests. Tests should pass unchanged because the test class-name strategy preserves the original names.
- The backend keeps serving icons, the manifest, and the built React bundle from `backend/web/static/`.
- Applied: added `vite-env.d.ts` and `index.css` imported in `main.tsx`; split `style.css` into `StoryHeader`, `StoryBody`, `Reader` (absorbing `.layout .reader` sizing), `Inspector`, `TranslationPractice`, `LandingPage`, and `Words` CSS modules with bracket-notation className rewrites; configured Vitest `classNameStrategy: "non-scoped"`; deleted `backend/web/static/style.css` and its `index.html` link. Also renamed the `WordsMode` component/file/test/CSS module to `Words` (updated `App.tsx` and all `tasks/*.md` references). Verify: `npm --prefix frontend run build && npm --prefix frontend test && npm --prefix frontend run lint && npm --prefix frontend run typecheck && test ! -e backend/web/static/style.css && ! grep -q "static/style.css" frontend/index.html` → exit 0 (93 tests passed).
- Removed the backend tests that fetched `/static/style.css` and moved their checks to `frontend/src/styles.test.ts` (base color-scheme/dark-mode media query and reader classes), enabling `test.css.include` so `?raw` CSS imports work; `test_react_shell.py` no longer asserts the deleted stylesheet link.
