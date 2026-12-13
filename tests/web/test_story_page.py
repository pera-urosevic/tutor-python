from pathlib import Path

from fastapi.testclient import TestClient

from backend.config import Settings
from backend.db import Database
from backend.schemas import SentencePayload, StoryPayload
from backend.web.app import create_app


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


def make_client(tmp_path: Path, direction: str) -> TestClient:
	db_path = tmp_path / "tutor.db"
	database = Database(db_path)
	try:
		database.save_story(make_story())
	finally:
		database.close()
	return TestClient(create_app(Settings(db_path=str(db_path), direction=direction)))


def test_stylesheet_defines_reader_classes(client: TestClient) -> None:
	response = client.get("/static/style.css")

	assert response.status_code == 200
	assert ".reader" in response.text
	assert ".reader .word" in response.text


def test_story_text_direction_follows_settings(tmp_path: Path) -> None:
	with make_client(tmp_path, "rtl") as rtl_client:
		rtl_response = rtl_client.get("/api/story")
	with make_client(tmp_path, "ltr") as ltr_client:
		ltr_response = ltr_client.get("/api/story")

	assert rtl_response.json()["direction"] == "rtl"
	assert ltr_response.json()["direction"] == "ltr"
