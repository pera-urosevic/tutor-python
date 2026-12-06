# Load or generate the startup story

## Description

Replace the sample story in `TutorApp` with the real startup flow: load the latest story from SQLite, generate and save a new one through `generate_story` when the database is empty, and bind a key to regenerate on demand or after a failure.

## Files

- `app/main.py`

## Checklist

- [ ] On mount, load `latest_story()` and show it when present
- [ ] Otherwise generate a story with `generate_story(load_config())` and persist it
- [ ] Bind a key to generate and save a fresh story
- [ ] Show a toast and keep the previous story when generation fails

## Verification

- Command: `none`
- Expect: `manual`
- Manual: Delete the database, launch the app with a local model running, and confirm a story is generated and saved; relaunch and confirm it is loaded from SQLite without calling the model.

## Notes

Requires tasks 006, 010, and 017. Do not remove the temporary sample until the real flow works. Run the project checks before completion.
