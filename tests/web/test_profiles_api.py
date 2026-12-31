from pathlib import Path
from typing import cast

from fastapi.testclient import TestClient

from backend.config import Settings
from backend.crypto import KEY_PREFIX
from backend.db import Database
from backend.web.api import PROFILE_NAME_EXISTS_TEXT
from backend.web.app import create_app


def _profiles(client: TestClient) -> list[dict[str, object]]:
	response = client.get("/api/profiles")
	assert response.status_code == 200
	return cast(list[dict[str, object]], response.json())


def _raw_key(settings: Settings, profile_id: int) -> str:
	with Database(Path(settings.db_path)) as database:
		row: tuple[str] | None = database.connection.execute(
			"SELECT ai_key FROM profiles WHERE id = ?", (profile_id,)
		).fetchone()
	assert row is not None
	return row[0]


def test_profile_responses_never_include_ai_key_and_expose_has_key(
	settings: Settings,
) -> None:
	app = create_app(settings)
	with TestClient(app, base_url="http://127.0.0.1") as client:
		profiles = _profiles(client)
		assert len(profiles) == 1
		default = profiles[0]
		assert default["name"] == "Default"
		assert default["is_active"] is True
		assert default["has_key"] is True
		assert "ai_key" not in default

		created = client.post(
			"/api/profiles",
			json={"name": "No key", "target_lang": "fr", "ai_key": ""},
		)
		assert created.status_code == 201
		created_payload = cast(dict[str, object], created.json())
		assert created_payload["name"] == "No key"
		assert created_payload["target_lang"] == "fr"
		assert created_payload["has_key"] is False
		assert "ai_key" not in created_payload

		with_key = client.post(
			"/api/profiles",
			json={"name": "With key", "target_lang": "de", "ai_key": "secret-key"},
		)
		assert with_key.status_code == 201
		with_key_payload = cast(dict[str, object], with_key.json())
		assert with_key_payload["has_key"] is True
		assert "ai_key" not in with_key_payload
		assert "secret-key" not in with_key.text

		listed = _profiles(client)
		assert all("ai_key" not in profile for profile in listed)
		assert all("has_key" in profile for profile in listed)


def test_profile_update_preserves_existing_key_when_empty_or_omitted(
	settings: Settings,
) -> None:
	app = create_app(settings)
	with TestClient(app, base_url="http://127.0.0.1") as client:
		default = _profiles(client)[0]
		default_id = cast(int, default["id"])
		omitted = client.put(
			f"/api/profiles/{default_id}",
			json={"name": "Default", "target_lang": "fr"},
		)
		assert omitted.status_code == 200
		omitted_payload = cast(dict[str, object], omitted.json())
		assert omitted_payload["target_lang"] == "fr"
		assert omitted_payload["has_key"] is True
		assert "ai_key" not in omitted_payload
		raw = _raw_key(settings, default_id)
		assert raw.startswith(KEY_PREFIX)
		assert "test-key" not in raw
		with Database(Path(settings.db_path)) as database:
			profile = database.get_profile(default_id)
		assert profile is not None
		assert profile.ai_key == "test-key"

		empty = client.put(
			f"/api/profiles/{default_id}",
			json={"name": "Default", "target_lang": "de", "ai_key": ""},
		)
		assert empty.status_code == 200
		assert cast(dict[str, object], empty.json())["has_key"] is True
		with Database(Path(settings.db_path)) as database:
			profile = database.get_profile(default_id)
		assert profile is not None
		assert profile.ai_key == "test-key"

		replaced = client.put(
			f"/api/profiles/{default_id}",
			json={"name": "Default", "target_lang": "it", "ai_key": "new-secret"},
		)
		assert replaced.status_code == 200
		replaced_payload = cast(dict[str, object], replaced.json())
		assert replaced_payload["has_key"] is True
		assert "ai_key" not in replaced_payload
		assert "new-secret" not in replaced.text
		with Database(Path(settings.db_path)) as database:
			profile = database.get_profile(default_id)
		assert profile is not None
		assert profile.ai_key == "new-secret"
		raw_replaced = _raw_key(settings, default_id)
		assert raw_replaced.startswith(KEY_PREFIX)
		assert "new-secret" not in raw_replaced


def test_profile_duplicate_names_and_validation_errors(settings: Settings) -> None:
	app = create_app(settings)
	with TestClient(app, base_url="http://127.0.0.1") as client:
		first = client.post("/api/profiles", json={"name": "Second"})
		assert first.status_code == 201
		duplicate = client.post("/api/profiles", json={"name": "Second"})
		assert duplicate.status_code == 409
		assert duplicate.json()["detail"] == PROFILE_NAME_EXISTS_TEXT

		third = client.post("/api/profiles", json={"name": "Third"})
		assert third.status_code == 201
		third_id = cast(dict[str, object], third.json())["id"]
		rename = client.put(
			f"/api/profiles/{third_id}",
			json={"name": "Second"},
		)
		assert rename.status_code == 409
		assert rename.json()["detail"] == PROFILE_NAME_EXISTS_TEXT
		with Database(Path(settings.db_path)) as database:
			profile = database.get_profile(cast(int, third_id))
		assert profile is not None
		assert profile.name == "Third"

		blank_name = client.post("/api/profiles", json={"name": "   "})
		assert blank_name.status_code == 422
		bad_direction = client.post(
			"/api/profiles",
			json={"name": "Bad", "direction": "sideways"},
		)
		assert bad_direction.status_code == 422
		for method, url in (
			("put", "/api/profiles/9999"),
			("delete", "/api/profiles/9999"),
			("post", "/api/profiles/9999/activate"),
		):
			response = client.request(method, url, json={"name": "Missing"})
			assert response.status_code == 404
