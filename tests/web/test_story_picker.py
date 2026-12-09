import time
from pathlib import Path

from fastapi.testclient import TestClient

from app.config import Settings
from app.db import Database
from app.schemas import SentencePayload, StoryPayload, WordGloss
from app.web.app import create_app

GENERATING_TEXT = "Generating story..."
GENERATED_TITLE = "Generated story"


def make_story(title: str, word: str = "hola", translation: str = "hello") -> StoryPayload:
	return StoryPayload(
		title=title,
		target_lang="es",
		native_lang="en",
		sentences=[
			SentencePayload(
				text=f"{word}.",
				glosses=[WordGloss(surface=word, lemma=word, translation=translation, pos="INTJ")],
			)
		],
	)


def seed(tmp_path: Path, stories: list[StoryPayload]) -> Settings:
	settings = Settings(db_path=str(tmp_path / "tutor.db"))
	database = Database(Path(settings.db_path))
	try:
		for story in stories:
			database.save_story(story)
	finally:
		database.close()
	return settings


def story_ids(settings: Settings) -> list[int]:
	database = Database(Path(settings.db_path))
	try:
		return [summary.id for summary in database.list_stories()]
	finally:
		database.close()


def poll_story(client: TestClient, expected: str, timeout: float = 5.0) -> str:
	deadline = time.monotonic() + timeout
	while time.monotonic() < deadline:
		response = client.get("/story")
		if expected in response.text:
			return response.text
		time.sleep(0.01)
	raise AssertionError(f"{expected!r} did not appear in /story")


def test_picker_lists_all_stories_and_selects_latest(tmp_path: Path) -> None:
	settings = seed(tmp_path, [make_story("Vieja"), make_story("Nueva")])
	newest_id = story_ids(settings)[0]

	with TestClient(create_app(settings)) as client:
		response = client.get("/")

	assert response.status_code == 200
	assert "Vieja" in response.text
	assert "Nueva" in response.text
	assert f'<option value="{newest_id}" selected>' in response.text
	assert 'hx-confirm="Remove this story?"' in response.text


def test_selecting_older_story_renders_it(tmp_path: Path) -> None:
	settings = seed(
		tmp_path,
		[make_story("Vieja", word="viejo"), make_story("Nueva", word="nuevo")],
	)
	older_id = story_ids(settings)[1]

	with TestClient(create_app(settings)) as client:
		response = client.get(f"/story/select?story_id={older_id}")

	assert response.status_code == 200
	assert "Vieja" in response.text
	assert "viejo." in response.text
	assert f'<option value="{older_id}" selected>' in response.text


def test_selecting_unknown_story_returns_404(tmp_path: Path) -> None:
	settings = seed(tmp_path, [make_story("Vieja")])

	with TestClient(create_app(settings)) as client:
		response = client.get("/story/select?story_id=999")

	assert response.status_code == 404


def test_delete_removes_selected_story_and_renders_newest_remaining(tmp_path: Path) -> None:
	settings = seed(tmp_path, [make_story("Vieja"), make_story("Nueva")])
	newest_id = story_ids(settings)[0]

	with TestClient(create_app(settings)) as client:
		response = client.post("/story/delete", data={"story_id": str(newest_id)})

	assert response.status_code == 200
	assert "Vieja" in response.text
	assert "Nueva" not in response.text
	remaining = story_ids(settings)
	assert len(remaining) == 1


def test_deleting_last_story_starts_generation(tmp_path: Path) -> None:
	settings = seed(tmp_path, [make_story("Vieja")])
	story_id = story_ids(settings)[0]

	with TestClient(create_app(settings)) as client:
		response = client.post("/story/delete", data={"story_id": str(story_id)})
		assert GENERATING_TEXT in response.text
		body = poll_story(client, f">{GENERATED_TITLE}</h1>")

	assert GENERATED_TITLE in body


def test_picker_syncs_after_generation(tmp_path: Path) -> None:
	settings = seed(tmp_path, [make_story("Vieja")])

	with TestClient(create_app(settings)) as client:
		client.post("/story/regenerate")
		body = poll_story(client, f">{GENERATED_TITLE}</h1>")

	newest_id = story_ids(settings)[0]
	assert f'<option value="{newest_id}" selected>' in body
	assert "Vieja" in body


def test_word_lookup_uses_displayed_story(tmp_path: Path) -> None:
	settings = seed(
		tmp_path,
		[
			make_story("Vieja", word="viejo", translation="old"),
			make_story("Nueva", word="nuevo", translation="new"),
		],
	)
	older_id = story_ids(settings)[1]

	with TestClient(create_app(settings)) as client:
		response = client.post(
			"/select",
			data={"sentence": "0", "token": "0", "story_id": str(older_id)},
		)

	assert response.status_code == 200
	assert "old" in response.text
	assert "new" not in response.text
	assert f'data-story="{older_id}"' in response.text


def test_word_spans_carry_displayed_story_id(tmp_path: Path) -> None:
	settings = seed(tmp_path, [make_story("Vieja")])
	story_id = story_ids(settings)[0]

	with TestClient(create_app(settings)) as client:
		response = client.get("/")

	assert f'data-story="{story_id}"' in response.text
	assert f'"story_id": {story_id}' in response.text
