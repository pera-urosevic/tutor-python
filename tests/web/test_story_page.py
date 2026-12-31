from pathlib import Path
from typing import cast

from fastapi.testclient import TestClient

from backend.config import Settings
from backend.db import Database
from backend.schemas import SentenceDraft, StoryDraft, WordDraft, WordGloss
from backend.web.app import create_app


def test_story_page_is_idle_with_no_stories(settings: Settings) -> None:
	app = create_app(settings)
	with TestClient(app, base_url="http://127.0.0.1") as client:
		response = client.get("/api/story")
	assert response.status_code == 200
	payload = cast(dict[str, object], response.json())
	assert payload["state"] == "idle"
	assert payload["story"] is None
	assert payload["selected_story_id"] is None
	assert payload["stories"] == []
	assert payload["direction"] == "ltr"
	assert payload["target_lang"] == settings.target_lang
	assert payload["native_lang"] == settings.native_lang


def test_story_page_shows_latest_saved_story(settings: Settings) -> None:
	gloss = WordGloss(
		surface="Hola",
		lemma="hola",
		translation="hello",
		pos="INTJ",
		pronunciation="OH-lah",
	)
	draft = StoryDraft(
		title="Cuento",
		target_lang=settings.target_lang,
		native_lang=settings.native_lang,
		sentences=[
			SentenceDraft(
				text="Hola mundo.",
				words=[
					WordDraft(surface="Hola", normalized="hola", gloss=gloss),
					WordDraft(surface="mundo.", normalized="mundo", gloss=None),
				],
			)
		],
	)
	with Database(Path(settings.db_path)) as database:
		saved = database.save_story(draft)
	app = create_app(settings)
	with TestClient(app, base_url="http://127.0.0.1") as client:
		response = client.get("/api/story")
	assert response.status_code == 200
	payload = cast(dict[str, object], response.json())
	assert payload["state"] == "ready"
	assert payload["selected_story_id"] == saved.id
	stories = cast(list[dict[str, object]], payload["stories"])
	assert [story["id"] for story in stories] == [saved.id]
	story = cast(dict[str, object], payload["story"])
	assert story["id"] == saved.id
	assert story["title"] == "Cuento"
	sentences = cast(list[dict[str, object]], story["sentences"])
	assert len(sentences) == 1
	assert sentences[0]["text"] == "Hola mundo."
	assert sentences[0]["tokens"] == ["Hola", "mundo."]
