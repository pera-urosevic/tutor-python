from pathlib import Path
from typing import cast
from urllib.parse import quote

import pytest
from fastapi.testclient import TestClient

from backend.config import Settings
from backend.db import Database
from backend.schemas import SentenceDraft, StoryDraft, WordDraft, WordGloss
from backend.web import service
from backend.web.api import STORY_NOT_FOUND_TEXT
from backend.web.app import create_app


def _seed_story(settings: Settings) -> tuple[int, list[int]]:
	hola = WordGloss(
		surface="Hola",
		lemma="hola",
		translation="hello",
		pos="INTJ",
		pronunciation="OH-lah",
	)
	adios = WordGloss(surface="Adiós", lemma="adiós", translation="bye", pos="INTJ")
	draft = StoryDraft(
		title="Saludo",
		target_lang="es",
		native_lang="en",
		sentences=[
			SentenceDraft(
				text="Hola mundo.",
				words=[
					WordDraft(surface="Hola", normalized="hola", gloss=hola),
					WordDraft(surface="mundo.", normalized="mundo", gloss=None),
				],
			),
			SentenceDraft(
				text="Adiós.",
				words=[WordDraft(surface="Adiós.", normalized="adiós", gloss=adios)],
			),
		],
	)
	with Database(Path(settings.db_path)) as database:
		saved = database.save_story(draft)
		database.put_audio(saved.sentence_ids[0], b"ogg-audio")
	return saved.id, saved.sentence_ids


def test_select_returns_gloss_lookup_links_direction_and_audio(
	settings: Settings,
	monkeypatch: pytest.MonkeyPatch,
) -> None:
	story_id, sentence_ids = _seed_story(settings)

	def fail_lookup(*_args: object) -> None:
		raise AssertionError("select must not call the LLM")

	monkeypatch.setattr(service.chains, "lookup_gloss", fail_lookup)
	app = create_app(settings)
	with TestClient(app, base_url="http://127.0.0.1") as client:
		response = client.post(
			"/api/select",
			json={"sentence": 0, "token": 0, "story_id": story_id},
		)
	assert response.status_code == 200
	payload = cast(dict[str, object], response.json())
	gloss = cast(dict[str, object], payload["gloss"])
	assert gloss["lemma"] == "hola"
	assert gloss["translation"] == "hello"
	assert gloss["pos"] == "INTJ"
	assert gloss["pronunciation"] == "OH-lah"
	assert payload["word_text"] == "Hola"
	assert payload["sentence_text"] == "Hola mundo."
	assert payload["direction"] == "ltr"
	assert payload["audio_url"] == f"/api/audio/{sentence_ids[0]}"
	expected_word_link = settings.lookup_url.replace("{word}", quote("Hola", safe=""))
	expected_sentence_link = settings.lookup_url.replace("{word}", quote("Hola mundo.", safe=""))
	assert payload["lookup_link"] == expected_word_link
	assert payload["sentence_lookup_link"] == expected_sentence_link


def test_select_returns_null_gloss_and_null_audio_when_missing(settings: Settings) -> None:
	_story_id, sentence_ids = _seed_story(settings)
	app = create_app(settings)
	with TestClient(app, base_url="http://127.0.0.1") as client:
		missed = client.post("/api/select", json={"sentence": 0, "token": 1})
		assert missed.status_code == 200
		missed_payload = cast(dict[str, object], missed.json())
		assert missed_payload["gloss"] is None
		assert missed_payload["word_text"] == "mundo."
		assert missed_payload["audio_url"] == f"/api/audio/{sentence_ids[0]}"

		no_audio = client.post("/api/select", json={"sentence": 1, "token": 0})
		assert no_audio.status_code == 200
		no_audio_payload = cast(dict[str, object], no_audio.json())
		assert no_audio_payload["gloss"] is not None
		assert no_audio_payload["audio_url"] is None


def test_select_scopes_to_active_pair_and_validates_indices(settings: Settings) -> None:
	active_id, _ = _seed_story(settings)
	foreign_draft = StoryDraft(
		title="Ajeno",
		target_lang="fr",
		native_lang="en",
		sentences=[SentenceDraft(text="Bonjour.", words=[])],
	)
	with Database(Path(settings.db_path)) as database:
		foreign_id = database.save_story(foreign_draft).id
	app = create_app(settings)
	with TestClient(app, base_url="http://127.0.0.1") as client:
		foreign = client.post(
			"/api/select", json={"sentence": 0, "token": 0, "story_id": foreign_id}
		)
		assert foreign.status_code == 404
		assert foreign.json()["detail"] == STORY_NOT_FOUND_TEXT

		missing_story = client.post(
			"/api/select", json={"sentence": 0, "token": 0, "story_id": 9999}
		)
		assert missing_story.status_code == 404
		assert missing_story.json()["detail"] == STORY_NOT_FOUND_TEXT

		missing_sentence = client.post(
			"/api/select", json={"sentence": 5, "token": 0, "story_id": active_id}
		)
		assert missing_sentence.status_code == 404
		assert missing_sentence.json()["detail"] == "Sentence not found"

		missing_token = client.post(
			"/api/select", json={"sentence": 0, "token": 9, "story_id": active_id}
		)
		assert missing_token.status_code == 404
		assert missing_token.json()["detail"] == "Word not found"

		latest = client.post("/api/select", json={"sentence": 0, "token": 0})
		assert latest.status_code == 200


def test_select_without_active_pair_story_is_404(settings: Settings) -> None:
	foreign_draft = StoryDraft(
		title="Ajeno",
		target_lang="fr",
		native_lang="en",
		sentences=[SentenceDraft(text="Bonjour.", words=[])],
	)
	with Database(Path(settings.db_path)) as database:
		database.save_story(foreign_draft)
	app = create_app(settings)
	with TestClient(app, base_url="http://127.0.0.1") as client:
		response = client.post("/api/select", json={"sentence": 0, "token": 0})
	assert response.status_code == 404
	assert response.json()["detail"] == STORY_NOT_FOUND_TEXT
