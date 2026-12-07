import re
from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.db import Database
from app.schemas import SentencePayload, StoryPayload
from app.web.app import create_app

WORD_PATTERN = re.compile(r'<span class="word"[^>]*>([^<]*)</span>')


def make_story() -> StoryPayload:
	return StoryPayload(
		title="El zorro",
		target_lang="es",
		native_lang="en",
		sentences=[
			SentencePayload(text="El zorro corre.", glosses=[]),
			SentencePayload(text="Hola mundo.", glosses=[]),
		],
	)


def make_client(
	tmp_path: Path,
	story: StoryPayload | None,
	direction: str = "ltr",
) -> TestClient:
	db_path = tmp_path / "tutor.db"
	database = Database(db_path)
	try:
		if story is not None:
			database.save_story(story)
	finally:
		database.close()
	settings = Settings(
		db_path=str(db_path),
		cache_dir=str(tmp_path / "cache"),
		direction=direction,
	)
	return TestClient(create_app(settings))


@pytest.fixture
def seeded_client(tmp_path: Path) -> Iterator[TestClient]:
	with make_client(tmp_path, make_story()) as test_client:
		yield test_client


def test_story_page_renders_title_languages_and_words(seeded_client: TestClient) -> None:
	response = seeded_client.get("/")

	assert response.status_code == 200
	assert "El zorro" in response.text
	assert "es → en" in response.text
	assert WORD_PATTERN.findall(response.text) == ["El", "zorro", "corre.", "Hola", "mundo."]


def test_empty_database_starts_generation(client: TestClient) -> None:
	response = client.get("/")

	assert response.status_code == 200
	assert "Generating story..." in response.text
	assert 'hx-trigger="every 2s"' in response.text


def test_token_containing_script_is_escaped(tmp_path: Path) -> None:
	story = StoryPayload(
		title="Unsafe",
		target_lang="es",
		native_lang="en",
		sentences=[SentencePayload(text="<script>alert(1)</script>", glosses=[])],
	)
	db_path = tmp_path / "unsafe.db"
	database = Database(db_path)
	try:
		database.save_story(story)
	finally:
		database.close()
	with TestClient(create_app(Settings(db_path=str(db_path)))) as test_client:
		response = test_client.get("/")

	assert response.status_code == 200
	assert "<script>alert" not in response.text
	assert "&lt;script&gt;" in response.text


def test_word_spans_carry_sentence_and_token_indexes(seeded_client: TestClient) -> None:
	response = seeded_client.get("/")

	assert 'data-sentence="0" data-token="0"' in response.text
	assert 'data-sentence="0" data-token="2"' in response.text
	assert 'data-sentence="1" data-token="1"' in response.text


def test_stylesheet_defines_reader_classes(client: TestClient) -> None:
	response = client.get("/static/style.css")

	assert response.status_code == 200
	assert ".reader" in response.text
	assert ".reader .word" in response.text


def test_story_text_direction_follows_settings(tmp_path: Path) -> None:
	with make_client(tmp_path, make_story(), direction="rtl") as rtl_client:
		rtl_response = rtl_client.get("/")
	with make_client(tmp_path, make_story()) as ltr_client:
		ltr_response = ltr_client.get("/")

	assert '<h2 class="story-title" dir="rtl">' in rtl_response.text
	assert '<article class="reader" dir="rtl">' in rtl_response.text
	assert '<h2 class="story-title" dir="ltr">' in ltr_response.text
	assert '<article class="reader" dir="ltr">' in ltr_response.text
