# Words options: flex wrap with content-sized buttons [DONE]

## Description

Lay out the Words answer options with flexbox instead of a fixed-column grid, so each button is only as wide as its own word and the options wrap onto a second row when they no longer fit. This removes the hard-coded `6rem` column minimum that let long words wrap inside a squeezed button.

## Files

- `frontend/src/components/Words.module.css`

## Checklist

- [x] Replace `display: grid` and `grid-template-columns` in `.words-options` with `display: flex` and `flex-wrap: wrap`
- [x] Center the rows with `justify-content: center` and keep `gap: 0.5rem`
- [x] Keep the `max-width: 40rem` cap so wrapping still happens on wide screens
- [x] Confirm the buttons keep their natural content width (no flex-grow/shrink rules added)

## Verification

- Command: `sed -n '/\.words-options {/,/}/p' frontend/src/components/Words.module.css`
- Expect: output contains `display: flex;`, `flex-wrap: wrap;`, `justify-content: center;` and `max-width: 40rem;`
- Manual: open the Words page with long option words and observe that buttons stay as wide as their text and wrap into centered rows.

## Notes

Do not change the `.words-option` button styles (hover, disabled, correct/wrong states) or any other class in the file.

- Applied: `.words-options` uses `display: flex;`, `flex-wrap: wrap;`, `justify-content: center;`, `gap: 0.5rem;`, and `max-width: 40rem;`, and `.words-option` has no flex-grow/shrink; the verification `sed` command shows all four expected declarations.
