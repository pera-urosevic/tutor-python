# Add inspector widget

## Description

Create `app/widgets/inspector.py` with an `Inspector` widget and a `ShowGloss` message that renders the selected word's lemma, translation, part of speech, and optional pronunciation, plus loading and error states.

## Files

- `app/widgets/inspector.py`

## Checklist

- [ ] Define `Inspector` as a `Static` widget
- [ ] Define a `ShowGloss` message carrying an optional gloss, a loading flag, and an optional error
- [ ] Render every `WordGloss` field with a placeholder for missing pronunciation
- [ ] Render the loading and error states

## Verification

- Command: `python3 -c "from app.widgets.inspector import Inspector, ShowGloss; print('ok')"`
- Expect: `output contains ok`
- Manual: Send a `ShowGloss` message from the app and confirm each state renders.

## Notes

Requires task 003. The inspector must only be updated from the main thread via messages. Run the project checks before completion.
