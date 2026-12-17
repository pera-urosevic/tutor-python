import time
from pathlib import Path
from typing import Any

from fastapi.testclient import TestClient

from backend.config import Settings
from backend.db import Database
from backend.schemas import SentencePayload, StoryPayload, WordGloss
from backend.web.app import create_app


def make_settings(tmp_path: Path) -> Settings:
	return Settings(
		db_path=str(tmp_path / "tutor.db"),
		ai_url="http://127.0.0.1:1234/v1",
		ai_key="default-key",
	)


def seed_story(settings: Settings, story: StoryPayload) -> None:
	database = Database(Path(settings.db_path))
	try:
		database.save_story(story)
	finally:
		database.close()


def french_story() -> StoryPayload:
	return StoryPayload(
		title="Bonjour",
		target_lang="fr",
		native_lang="de",
		sentences=[
			SentencePayload(
				text="Bonjour le monde.",
				glosses=[
					WordGloss(
						surface="Bonjour", lemma="bonjour", translation="hallo", pos="interjection"
					)
				],
			)
		],
	)


def test_activating_a_profile_applies_its_settings_without_restart(tmp_path: Path) -> None:
	settings = make_settings(tmp_path)
	seed_story(settings, french_story())
	database = Database(Path(settings.db_path))
	try:
		database.create_profile("Default", settings, active=True)
	finally:
		database.close()

	with TestClient(create_app(settings)) as client:
		before = client.get("/api/story").json()
		assert before["target_lang"] == "es"
		assert before["native_lang"] == "en"
		assert before["direction"] == "ltr"
		assert before["story"] is None

		created = client.post(
			"/api/profiles",
			json={
				"name": "French",
				"target_lang": "fr",
				"native_lang": "de",
				"direction": "rtl",
				"lookup_url": "https://dict.example/?w={word}",
				"ai_key": "french-key",
			},
		)
		assert created.status_code == 201
		profile = created.json()
		assert profile["is_active"] is False

		# A new profile stays inactive, so the running app keeps the old settings.
		unchanged = client.get("/api/story").json()
		assert unchanged["target_lang"] == "es"
		assert unchanged["story"] is None

		activated = client.post(f"/api/profiles/{profile['id']}/activate")
		assert activated.status_code == 200

		after = client.get("/api/story").json()
		assert after["target_lang"] == "fr"
		assert after["native_lang"] == "de"
		assert after["direction"] == "rtl"
		assert after["story"]["title"] == "Bonjour"

		selected = client.post(
			"/api/select",
			json={"sentence": 0, "token": 0, "story_id": after["selected_story_id"]},
		)
		assert selected.status_code == 200
		selection = selected.json()
		assert selection["direction"] == "rtl"
		assert selection["lookup_link"] == "https://dict.example/?w=Bonjour"
		assert selection["gloss"]["translation"] == "hallo"

	database = Database(Path(settings.db_path))
	try:
		active = database.active_profile()
	finally:
		database.close()
	assert active is not None
	assert active.name == "French"


def poll_story_title(client: TestClient, title: str, timeout: float = 5.0) -> dict[str, Any]:
	deadline = time.monotonic() + timeout
	while time.monotonic() < deadline:
		payload: dict[str, Any] = client.get("/api/story").json()
		story = payload["story"]
		if story is not None and story["title"] == title:
			return payload
		time.sleep(0.01)
	raise AssertionError(f"{title!r} did not appear in /api/story")


def test_generation_after_activation_uses_the_new_profile_settings(tmp_path: Path) -> None:
	settings = make_settings(tmp_path)
	database = Database(Path(settings.db_path))
	try:
		database.create_profile("Default", settings, active=True)
	finally:
		database.close()

	with TestClient(create_app(settings)) as client:
		profile = client.post(
			"/api/profiles",
			json={
				"name": "French",
				"target_lang": "fr",
				"native_lang": "de",
				"ai_key": "french-key",
			},
		).json()
		assert client.post(f"/api/profiles/{profile['id']}/activate").status_code == 200

		started = client.post("/api/story/regenerate", json={})
		assert started.status_code == 200
		payload = poll_story_title(client, "Generated story")

	assert payload["state"] == "ready"
	assert payload["story"]["target_lang"] == "fr"
	assert payload["story"]["native_lang"] == "de"
