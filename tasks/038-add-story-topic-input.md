# Add topic input for new stories [DONE]

## Description

Let the learner describe what the next story should be about: add a text input next to the "New story" button, submit its value with the regenerate request, and pass it to `chains.generate_story(settings, topic)` (which already accepts a topic and falls back to "an everyday situation" when it is empty).

## Files

- `app/web/templates/index.html`
- `app/web/app.py`
- `app/web/service.py`
- `app/web/static/style.css`
- `tests/web/test_story_flow.py`
- `tests/web/conftest.py`

## Checklist

- [x] Add a text input (form field `topic`, with a placeholder such as "Describe a topic…") next to the "New story" button in `index.html`, included in the HTMX post to `/story/regenerate` (check: `GET /` HTML contains the input and it is part of the regenerate request)
- [x] Accept `topic` as an optional form field in `POST /story/regenerate` and pass it through `StoryGenerator.start(topic)` into `chains.generate_story` (check: posting `topic=a brave fox` reaches the mocked generator with that value)
- [x] Strip surrounding whitespace and pass `None` for an empty topic so `generate_story` keeps its default (check: posting an empty or whitespace-only topic calls the generator with `None`)
- [x] Style the input so it sits inline with the button (check: `style.css` contains a rule for the topic input)
- [x] Update the web test fakes to accept the optional topic and add tests for topic forwarding and empty-topic fallback (check: `uv run pytest tests/web -q` exits 0)

## Verification

- Command: `uv run pytest tests/web/test_story_flow.py -q`
- Expect: `exit 0`
- Manual: start the app, type a topic, click "New story", and confirm the generated story follows that topic.

## Notes

Do not change `STORY_PROMPT`: it already has a `{topic}` placeholder. Keep the input outside the swapping `#story` partial so the typed value survives the generating/ready swaps. A generation that is already running keeps its original topic because `StoryGenerator.start()` is a no-op while running; do not queue a second generation. The "Try again" button in the error partial is out of scope. Before completion run `uv run ruff check .`, `uv run ruff format --check .`, and `uv run pyright .`.

- Item 1: `index.html` wraps the topic input (`name="topic"`, id `story-topic`) and the "New story" button in `form.new-story-form` carrying the existing `hx-post`/target/swap/indicator attributes, so Enter also submits; covered by `test_index_renders_topic_input`.
- Item 2: `POST /story/regenerate` accepts `topic: str = Form("")` and calls `generator.start(topic)`; `StoryGenerator.start(topic)` stores `_topic` and `_generate` passes it to `chains.generate_story(settings, topic)`; covered by `test_regenerate_forwards_topic`.
- Item 3: the route strips whitespace and passes `None` when empty, so `generate_story` keeps its "an everyday situation" default; covered by `test_regenerate_empty_topic_uses_default`.
- Item 4: added `.new-story-form` (flex row with gap) and `.story-topic` input styles to `style.css`.
- Item 5: updated the generate fakes in `tests/web/conftest.py` and `tests/web/test_story_flow.py` to accept the optional topic and added the three tests above.
- Checks: `uv run pytest tests/web/test_story_flow.py -q` → 9 passed; `uv run pytest -q` → 96 passed; `uv run ruff check .` → passed; `uv run ruff format --check .` → 67 files already formatted; `uv run pyright .` → 0 errors.
- Manual browser check (type a topic, click "New story", confirm the story follows it) still needs user confirmation.
