from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import chains
from app.config import Settings
from app.db import Database
from app.schemas import SentencePayload, StoryPayload, WordGloss
from app.web.app import create_app
from app.web.service import LOOKUP_ERROR_TEXT, context_hash, lookup_missing_gloss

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


def put_cached_gloss(settings: Settings, gloss: WordGloss) -> None:
	database = open_database(settings)
	try:
		database.put_gloss("es", "en", TOKEN, context_hash(SENTENCE_TEXT), gloss)
	finally:
		database.close()


def read_cached_gloss(settings: Settings) -> WordGloss | None:
	database = open_database(settings)
	try:
		return database.get_gloss("es", "en", TOKEN, context_hash(SENTENCE_TEXT))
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


def fail_lookup(*_args: object, **_kwargs: object) -> WordGloss:
	raise AssertionError("lookup_gloss must not be called")


def generate_gloss(
	_settings: Settings, _database: Database, _sentence: str, _token: str
) -> WordGloss:
	return make_gloss()


def no_gloss(_settings: Settings, _database: Database, _sentence: str, _token: str) -> None:
	return None


def test_cached_gloss_is_returned_without_lookup(
	settings: Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
	put_cached_gloss(settings, make_gloss())
	monkeypatch.setattr(chains, "lookup_gloss", fail_lookup)

	result = lookup_missing_gloss(settings, SENTENCE_TEXT, TOKEN)

	assert result is not None
	assert result.translation == "world"
	assert result.lemma == "mundo"
	assert result.pos == "noun"


def test_missing_gloss_is_generated_once_and_cached(
	settings: Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
	calls: list[tuple[str, str]] = []

	def fake_lookup(
		_settings: Settings, _database: Database, sentence: str, token: str
	) -> WordGloss:
		calls.append((sentence, token))
		return make_gloss()

	monkeypatch.setattr(chains, "lookup_gloss", fake_lookup)

	result = lookup_missing_gloss(settings, SENTENCE_TEXT, TOKEN)

	assert result == make_gloss()
	assert calls == [(SENTENCE_TEXT, TOKEN)]
	assert read_cached_gloss(settings) == make_gloss()


def test_select_returns_generated_gloss_fields(
	client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
	monkeypatch.setattr(chains, "lookup_gloss", generate_gloss)

	response = client.post("/select", data={"sentence": "0", "token": "1"})

	assert response.status_code == 200
	for expected in ("mundo", "world", "noun", "Lemma", "Part of speech", "(no pronunciation)"):
		assert expected in response.text


def test_select_marks_inspector_as_loading_indicator(
	client: TestClient, settings: Settings
) -> None:
	put_cached_gloss(settings, make_gloss())

	response = client.post("/select", data={"sentence": "0", "token": "1"})

	assert response.status_code == 200
	assert 'hx-indicator="#inspector"' in response.text


def test_lookup_error_renders_error_partial_with_retry(
	client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
	def boom(*_args: object, **_kwargs: object) -> WordGloss:
		raise RuntimeError("model down")

	monkeypatch.setattr(chains, "lookup_gloss", boom)

	response = client.post("/select", data={"sentence": "0", "token": "1"})

	assert response.status_code == 200
	assert LOOKUP_ERROR_TEXT in response.text
	assert 'class="inspector-retry"' in response.text
	assert 'hx-post="/select"' in response.text
	assert "Try again" in response.text


def test_none_result_renders_error_partial(
	client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
	monkeypatch.setattr(chains, "lookup_gloss", no_gloss)

	response = client.post("/select", data={"sentence": "0", "token": "1"})

	assert response.status_code == 200
	assert LOOKUP_ERROR_TEXT in response.text
	assert 'class="inspector-retry"' in response.text


def test_pronunciation_placeholder_after_cache_round_trip(
	client: TestClient, settings: Settings
) -> None:
	put_cached_gloss(settings, make_gloss())

	response = client.post("/select", data={"sentence": "0", "token": "1"})

	assert response.status_code == 200
	assert "world" in response.text
	assert "(no pronunciation)" in response.text


def test_select_renders_lookup_link(client: TestClient, settings: Settings) -> None:
	put_cached_gloss(settings, make_gloss())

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
	seed_story(settings)
	put_cached_gloss(settings, make_gloss())

	with TestClient(create_app(settings)) as client:
		response = client.post("/select", data={"sentence": "0", "token": "1"})

	assert response.status_code == 200
	assert "translate.google.com" not in response.text
	assert 'target="_blank"' not in response.text


def test_select_renders_sentence_lookup_link(client: TestClient, settings: Settings) -> None:
	put_cached_gloss(settings, make_gloss())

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
	seed_story(settings)
	put_cached_gloss(settings, make_gloss())

	with TestClient(create_app(settings)) as client:
		response = client.post("/select", data={"sentence": "0", "token": "1"})

	assert response.status_code == 200
	assert '<p class="inspector-sentence">Hola mundo</p>' in response.text
	assert 'target="_blank"' not in response.text


def test_select_does_not_render_sentence_link_on_error(
	client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
	def boom(*_args: object, **_kwargs: object) -> WordGloss:
		raise RuntimeError("model down")

	monkeypatch.setattr(chains, "lookup_gloss", boom)

	response = client.post("/select", data={"sentence": "0", "token": "1"})

	assert response.status_code == 200
	assert 'class="inspector-sentence"' not in response.text
	assert SENTENCE_TEXT not in response.text
