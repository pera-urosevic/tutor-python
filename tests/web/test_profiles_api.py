from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend.config import Settings
from backend.db import Database, Profile
from backend.web.api import MAX_REQUEST_BODY_BYTES
from backend.web.app import create_app


def make_client(tmp_path: Path) -> TestClient:
	settings = Settings(
		db_path=str(tmp_path / "tutor.db"),
		ai_url="http://127.0.0.1:1234/v1",
		ai_key="secret-key",
	)
	database = Database(Path(settings.db_path))
	try:
		database.create_profile("Default", settings, active=True)
	finally:
		database.close()
	return TestClient(create_app(settings))


def read_profiles(tmp_path: Path) -> list[Profile]:
	database = Database(Path(tmp_path / "tutor.db"))
	try:
		return database.list_profiles()
	finally:
		database.close()


def test_list_profiles_never_returns_the_key(tmp_path: Path) -> None:
	with make_client(tmp_path) as client:
		response = client.get("/api/profiles")

	assert response.status_code == 200
	profiles = response.json()
	assert [profile["name"] for profile in profiles] == ["Default"]
	assert profiles[0]["is_active"] is True
	assert profiles[0]["voice"] == "default"
	assert profiles[0]["has_key"] is True
	assert "ai_key" not in response.text
	assert "secret-key" not in response.text


def test_create_profile_inherits_active_settings_and_starts_inactive(tmp_path: Path) -> None:
	with make_client(tmp_path) as client:
		response = client.post("/api/profiles", json={"name": "Work"})

	assert response.status_code == 201
	created = response.json()
	assert created["name"] == "Work"
	assert created["is_active"] is False
	assert created["target_lang"] == "es"
	assert created["native_lang"] == "en"
	assert created["has_key"] is False
	assert "ai_key" not in response.text
	assert "secret-key" not in response.text


def test_create_profile_stores_the_key_without_returning_it(tmp_path: Path) -> None:
	with make_client(tmp_path) as client:
		response = client.post("/api/profiles", json={"name": "Work", "ai_key": "work-key"})
		assert response.status_code == 201
		assert response.json()["has_key"] is True
		assert "work-key" not in response.text
		assert "ai_key" not in response.text

	stored = {profile.name: profile for profile in read_profiles(tmp_path)}
	assert stored["Work"].ai_key == "work-key"


def test_create_duplicate_name_returns_409(tmp_path: Path) -> None:
	with make_client(tmp_path) as client:
		first = client.post("/api/profiles", json={"name": "Work"})
		second = client.post("/api/profiles", json={"name": "Work"})

	assert first.status_code == 201
	assert second.status_code == 409


def test_rename_to_an_existing_name_returns_409(tmp_path: Path) -> None:
	with make_client(tmp_path) as client:
		work = client.post("/api/profiles", json={"name": "Work"}).json()
		response = client.put(f"/api/profiles/{work['id']}", json={"name": "Default"})

	assert response.status_code == 409


def test_unknown_profile_id_returns_404(tmp_path: Path) -> None:
	with make_client(tmp_path) as client:
		assert client.put("/api/profiles/999", json={"name": "Ghost"}).status_code == 404
		assert client.delete("/api/profiles/999").status_code == 404
		assert client.post("/api/profiles/999/activate").status_code == 404


@pytest.mark.parametrize(
	"payload",
	[
		{"name": "Bad", "direction": "sideways"},
		{"name": "Bad", "level": "expert"},
		{"name": "Bad", "llm_timeout": 0},
		{"name": "Bad", "llm_timeout": -1},
		{"name": "Bad", "voice": ""},
		{"name": "Bad", "voice": "   "},
		{"name": "   "},
	],
)
def test_invalid_profile_values_return_422(tmp_path: Path, payload: dict[str, object]) -> None:
	with make_client(tmp_path) as client:
		response = client.post("/api/profiles", json=payload)

	assert response.status_code == 422


def test_create_profile_defaults_and_updates_voice(tmp_path: Path) -> None:
	with make_client(tmp_path) as client:
		created = client.post("/api/profiles", json={"name": "Work"})
		assert created.status_code == 201
		assert created.json()["voice"] == "default"

		updated = client.put(
			f"/api/profiles/{created.json()['id']}",
			json={"name": "Work", "voice": "  fr_FR  "},
		)
		assert updated.status_code == 200
		assert updated.json()["voice"] == "fr_FR"

		blank = client.put(
			f"/api/profiles/{created.json()['id']}",
			json={"name": "Work", "voice": "   "},
		)
		assert blank.status_code == 422

	assert {profile.name: profile.voice for profile in read_profiles(tmp_path)}["Work"] == "fr_FR"


def test_update_invalid_values_return_422(tmp_path: Path) -> None:
	with make_client(tmp_path) as client:
		default = client.get("/api/profiles").json()[0]
		response = client.put(
			f"/api/profiles/{default['id']}", json={"name": "Default", "direction": "up"}
		)

	assert response.status_code == 422


def test_update_keeps_the_stored_key_when_the_payload_key_is_empty(tmp_path: Path) -> None:
	with make_client(tmp_path) as client:
		default = client.get("/api/profiles").json()[0]
		response = client.put(
			f"/api/profiles/{default['id']}", json={"name": "Default", "ai_key": ""}
		)

	assert response.status_code == 200
	assert response.json()["has_key"] is True
	assert "secret-key" not in response.text
	assert read_profiles(tmp_path)[0].ai_key == "secret-key"


def test_update_replaces_the_key_when_one_is_sent(tmp_path: Path) -> None:
	with make_client(tmp_path) as client:
		default = client.get("/api/profiles").json()[0]
		response = client.put(
			f"/api/profiles/{default['id']}", json={"name": "Default", "ai_key": "new-key"}
		)

	assert response.status_code == 200
	assert response.json()["has_key"] is True
	assert "new-key" not in response.text
	assert read_profiles(tmp_path)[0].ai_key == "new-key"


def test_activate_keeps_exactly_one_active_profile(tmp_path: Path) -> None:
	with make_client(tmp_path) as client:
		work = client.post("/api/profiles", json={"name": "Work"}).json()
		response = client.post(f"/api/profiles/{work['id']}/activate")
		assert response.status_code == 200
		assert response.json()["is_active"] is True
		profiles = client.get("/api/profiles").json()

	assert [profile["name"] for profile in profiles if profile["is_active"]] == ["Work"]
	assert [profile.name for profile in read_profiles(tmp_path) if profile.is_active] == ["Work"]


def test_activation_refreshes_the_settings_holder(tmp_path: Path) -> None:
	with make_client(tmp_path) as client:
		french = client.post(
			"/api/profiles",
			json={"name": "French", "target_lang": "fr", "direction": "rtl"},
		).json()
		assert client.post(f"/api/profiles/{french['id']}/activate").status_code == 200
		story = client.get("/api/story").json()

	assert story["target_lang"] == "fr"
	assert story["direction"] == "rtl"


def test_updating_the_active_profile_refreshes_the_settings_holder(tmp_path: Path) -> None:
	with make_client(tmp_path) as client:
		default = client.get("/api/profiles").json()[0]
		client.put(f"/api/profiles/{default['id']}", json={"name": "Default", "target_lang": "de"})
		story = client.get("/api/story").json()

	assert story["target_lang"] == "de"


def test_delete_active_profile_reseeds_an_active_default(tmp_path: Path) -> None:
	with make_client(tmp_path) as client:
		french = client.post(
			"/api/profiles",
			json={"name": "French", "target_lang": "fr", "direction": "rtl"},
		).json()
		client.post(f"/api/profiles/{french['id']}/activate")
		assert client.get("/api/story").json()["target_lang"] == "fr"
		response = client.delete(f"/api/profiles/{french['id']}")
		profiles = client.get("/api/profiles").json()
		story = client.get("/api/story").json()

	assert response.status_code == 200
	active = [profile for profile in profiles if profile["is_active"]]
	assert [profile["name"] for profile in active] == ["Default"]
	assert story["target_lang"] == "es"
	assert story["direction"] == "ltr"


def test_delete_only_profile_creates_a_new_active_default(tmp_path: Path) -> None:
	settings = Settings(db_path=str(tmp_path / "tutor.db"))
	with TestClient(create_app(settings)) as client:
		only = client.post("/api/profiles", json={"name": "Only"}).json()
		assert only["is_active"] is True
		response = client.delete(f"/api/profiles/{only['id']}")
		profiles = response.json()

	assert response.status_code == 200
	assert [profile["name"] for profile in profiles] == ["Default"]
	assert profiles[0]["is_active"] is True
	assert profiles[0]["target_lang"] == "es"
	assert profiles[0]["has_key"] is False


def test_delete_inactive_profile_keeps_the_active_one(tmp_path: Path) -> None:
	with make_client(tmp_path) as client:
		work = client.post("/api/profiles", json={"name": "Work"}).json()
		profiles = client.delete(f"/api/profiles/{work['id']}").json()

	assert [profile["name"] for profile in profiles] == ["Default"]
	assert profiles[0]["is_active"] is True


def test_no_profile_response_exposes_the_key(tmp_path: Path) -> None:
	with make_client(tmp_path) as client:
		default = client.get("/api/profiles").json()[0]
		responses = [
			client.get("/api/profiles"),
			client.post("/api/profiles", json={"name": "Work", "ai_key": "work-key"}),
			client.put(f"/api/profiles/{default['id']}", json={"name": "Default"}),
			client.post(f"/api/profiles/{default['id']}/activate"),
			client.delete(f"/api/profiles/{default['id']}"),
		]

	for response in responses:
		assert response.status_code < 400
		assert "ai_key" not in response.text
		assert "secret-key" not in response.text
		assert "work-key" not in response.text


def test_profile_mutations_reject_a_foreign_origin(tmp_path: Path) -> None:
	with make_client(tmp_path) as client:
		response = client.post(
			"/api/profiles", json={"name": "Work"}, headers={"origin": "http://evil.test"}
		)

	assert response.status_code == 403
	assert response.json()["detail"] == "Untrusted request origin"


def test_profile_mutation_rejects_an_oversized_body(tmp_path: Path) -> None:
	with make_client(tmp_path) as client:
		response = client.post(
			"/api/profiles",
			json={"name": "Work", "lookup_url": "a" * MAX_REQUEST_BODY_BYTES},
		)

	assert response.status_code == 413
