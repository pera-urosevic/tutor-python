from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import chains
from app.config import Settings
from app.db import Database
from app.schemas import SentencePayload, StoryPayload, WordGloss
from app.web.app import create_app
from app.web.service import LOOKUP_ERROR_TEXT, lookup_missing_gloss

SENTENCE_TEXT = "Hola mundo"
TOKEN = "mundo"


def make_story() -> StoryPayload:
	return StoryPayload(
		title="Saludos",
		target_lang="es",
		native_lang="en",
		sentences=[SentencePayload(text=SENTENCE_TEXT, glosses=[])],
	)


def make_gloss() -> WordGloss:
	return WordGloss(surface=TOKEN, lemma="mundo", translation="world", pos="noun")


def make_settings(tmp_path: Path) -> Settings:
	return Settings(db_path=str(tmp_path / "tutor.db"))


def open_database(settings: Settings) -> Database:
	return Database(Path(settings.db_path))


def seed_story(settings: Settings) -> None:
	database = open_database(settings)
	try:
		database.save_story(make_story())
	finally:
		database.close()


def seed_story_with_gloss(settings: Settings) -> None:
	database = open_database(settings)
	try:
		database.save_story(
			StoryPayload(
				title="Saludos",
				target_lang="es",
				native_lang="en",
				sentences=[SentencePayload(text=SENTENCE_TEXT, glosses=[make_gloss()])],
			)
		)
	finally:
		database.close()


@pytest.fixture
def settings(tmp_path: Path) -> Settings:
	settings = make_settings(tmp_path)
	seed_story(settings)
	return settings


@pytest.fixture
def client(settings: Settings) -> Iterator[TestClient]:
	with TestClient(create_app(settings)) as test_client:
		yield test_client


def test_lookup_missing_gloss_delegates_without_cache_access(
	settings: Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
	calls: list[tuple[str, str]] = []

	def fake_lookup(
		_settings: Settings, _database: Database, sentence: str, token: str
	) -> WordGloss:
		calls.append((sentence, token))
		return make_gloss()

	def fail_cache(*_args: object, **_kwargs: object) -> None:
		raise AssertionError("lookup_missing_gloss must not access the gloss cache")

	monkeypatch.setattr(chains, "lookup_gloss", fake_lookup)
	monkeypatch.setattr(Database, "get_gloss", fail_cache)
	monkeypatch.setattr(Database, "put_gloss", fail_cache)

	result = lookup_missing_gloss(settings, SENTENCE_TEXT, TOKEN)

	assert result == make_gloss()
	assert calls == [(SENTENCE_TEXT, TOKEN)]


def test_select_renders_gloss_fields_from_story(client: TestClient, settings: Settings) -> None:
	seed_story_with_gloss(settings)

	response = client.post("/select", data={"sentence": "0", "token": "1"})

	assert response.status_code == 200
	for expected in ("mundo", "world", "noun", "Lemma", "Part of speech", "(no pronunciation)"):
		assert expected in response.text


def test_select_marks_inspector_as_loading_indicator(
	client: TestClient, settings: Settings
) -> None:
	seed_story_with_gloss(settings)

	response = client.post("/select", data={"sentence": "0", "token": "1"})

	assert response.status_code == 200
	assert 'hx-indicator="#inspector"' in response.text


def test_miss_renders_error_partial(client: TestClient) -> None:
	response = client.post("/select", data={"sentence": "0", "token": "1"})

	assert response.status_code == 200
	assert LOOKUP_ERROR_TEXT in response.text
	assert "Try again" not in response.text


def test_pronunciation_placeholder_after_story_round_trip(
	client: TestClient, settings: Settings
) -> None:
	seed_story_with_gloss(settings)

	response = client.post("/select", data={"sentence": "0", "token": "1"})

	assert response.status_code == 200
	assert "world" in response.text
	assert "(no pronunciation)" in response.text


def test_select_renders_lookup_link(client: TestClient, settings: Settings) -> None:
	seed_story_with_gloss(settings)

	response = client.post("/select", data={"sentence": "0", "token": "1"})

	assert response.status_code == 200
	assert 'href="https://translate.google.com/?text=mundo"' in response.text
	assert 'target="_blank"' in response.text
	assert 'rel="noopener noreferrer"' in response.text


def test_select_encodes_word_in_lookup_link(tmp_path: Path) -> None:
	settings = make_settings(tmp_path)
	database = open_database(settings)
	try:
		database.save_story(
			StoryPayload(
				title="Preguntas",
				target_lang="es",
				native_lang="en",
				sentences=[
					SentencePayload(
						text="¿Qué?",
						glosses=[
							WordGloss(
								surface="¿Qué?", lemma="qué", translation="what", pos="pronoun"
							)
						],
					)
				],
			)
		)
	finally:
		database.close()

	with TestClient(create_app(settings)) as client:
		response = client.post("/select", data={"sentence": "0", "token": "0"})

	assert response.status_code == 200
	assert 'href="https://translate.google.com/?text=%C2%BFQu%C3%A9%3F"' in response.text


def test_select_hides_lookup_link_when_lookup_url_empty(tmp_path: Path) -> None:
	settings = Settings(db_path=str(tmp_path / "tutor.db"), lookup_url="")
	seed_story_with_gloss(settings)

	with TestClient(create_app(settings)) as client:
		response = client.post("/select", data={"sentence": "0", "token": "1"})

	assert response.status_code == 200
	assert "translate.google.com" not in response.text
	assert 'target="_blank"' not in response.text


def test_select_renders_sentence_lookup_link(client: TestClient, settings: Settings) -> None:
	seed_story_with_gloss(settings)

	response = client.post("/select", data={"sentence": "0", "token": "1"})

	assert response.status_code == 200
	assert 'class="inspector-sentence"' in response.text
	assert 'href="https://translate.google.com/?text=Hola%20mundo"' in response.text
	assert ">Hola mundo</a>" in response.text
	assert 'target="_blank"' in response.text
	assert 'rel="noopener noreferrer"' in response.text


def test_select_encodes_sentence_in_lookup_link(tmp_path: Path) -> None:
	settings = make_settings(tmp_path)
	database = open_database(settings)
	try:
		database.save_story(
			StoryPayload(
				title="Preguntas",
				target_lang="es",
				native_lang="en",
				sentences=[
					SentencePayload(
						text="¿Qué?",
						glosses=[
							WordGloss(
								surface="¿Qué?", lemma="qué", translation="what", pos="pronoun"
							)
						],
					)
				],
			)
		)
	finally:
		database.close()

	with TestClient(create_app(settings)) as client:
		response = client.post("/select", data={"sentence": "0", "token": "0"})

	assert response.status_code == 200
	assert (
		'<p class="inspector-sentence"><a href="https://translate.google.com/?text=%C2%BFQu%C3%A9%3F"'
		in response.text
	)


def test_select_renders_plain_sentence_when_lookup_url_empty(tmp_path: Path) -> None:
	settings = Settings(db_path=str(tmp_path / "tutor.db"), lookup_url="")
	seed_story_with_gloss(settings)

	with TestClient(create_app(settings)) as client:
		response = client.post("/select", data={"sentence": "0", "token": "1"})

	assert response.status_code == 200
	assert '<p class="inspector-sentence">Hola mundo</p>' in response.text
	assert 'target="_blank"' not in response.text


def test_select_renders_lookup_links_on_error(client: TestClient) -> None:
	response = client.post("/select", data={"sentence": "0", "token": "1"})

	assert response.status_code == 200
	assert LOOKUP_ERROR_TEXT in response.text
	assert 'href="https://translate.google.com/?text=mundo"' in response.text
	assert 'href="https://translate.google.com/?text=Hola%20mundo"' in response.text
	assert ">Hola mundo</a>" in response.text
	assert 'target="_blank"' in response.text
	assert 'rel="noopener noreferrer"' in response.text


def test_select_renders_plain_links_on_error_when_lookup_url_empty(tmp_path: Path) -> None:
	settings = Settings(db_path=str(tmp_path / "tutor.db"), lookup_url="")
	seed_story(settings)

	with TestClient(create_app(settings)) as client:
		response = client.post("/select", data={"sentence": "0", "token": "1"})

	assert response.status_code == 200
	assert LOOKUP_ERROR_TEXT in response.text
	assert '<h2 class="inspector-word" dir="ltr">mundo</h2>' in response.text
	assert '<p class="inspector-sentence">Hola mundo</p>' in response.text
	assert 'target="_blank"' not in response.text
