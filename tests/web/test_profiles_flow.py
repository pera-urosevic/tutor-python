from typing import cast

from fastapi.testclient import TestClient

from backend.config import Settings, SettingsStore
from backend.web.app import create_app


def test_updating_active_profile_refreshes_store_without_restart(
	settings: Settings,
) -> None:
	app = create_app(settings)
	store = cast(SettingsStore, app.state.settings_store)
	with TestClient(app, base_url="http://127.0.0.1") as client:
		before = cast(dict[str, object], client.get("/api/story").json())
		assert before["target_lang"] == "es"
		assert before["direction"] == "ltr"

		profile = cast(list[dict[str, object]], client.get("/api/profiles").json())[0]
		profile_id = cast(int, profile["id"])
		updated = client.put(
			f"/api/profiles/{profile_id}",
			json={
				"name": "Default",
				"target_lang": "fr",
				"native_lang": "en",
				"direction": "rtl",
				"level": "beginner",
				"chat_model": "other-model",
				"voice": "emma",
				"llm_timeout": 12.5,
			},
		)
		assert updated.status_code == 200
		updated_payload = cast(dict[str, object], updated.json())
		assert updated_payload["target_lang"] == "fr"
		assert updated_payload["direction"] == "rtl"
		assert updated_payload["chat_model"] == "other-model"
		assert updated_payload["has_key"] is True

		after = cast(dict[str, object], client.get("/api/story").json())
		assert after["target_lang"] == "fr"
		assert after["native_lang"] == "en"
		assert after["direction"] == "rtl"
	assert store.settings.target_lang == "fr"
	assert store.settings.native_lang == "en"
	assert store.settings.direction == "rtl"
	assert store.settings.chat_model == "other-model"
	assert store.settings.ai_key == "test-key"


def test_activating_profile_applies_immediately_and_deleting_active_restores_default(
	settings: Settings,
) -> None:
	app = create_app(settings)
	store = cast(SettingsStore, app.state.settings_store)
	with TestClient(app, base_url="http://127.0.0.1") as client:
		created = client.post(
			"/api/profiles",
			json={
				"name": "French",
				"target_lang": "fr",
				"native_lang": "en",
				"direction": "rtl",
				"ai_key": "french-key",
			},
		)
		assert created.status_code == 201
		french_id = cast(int, cast(dict[str, object], created.json())["id"])

		activated = client.post(f"/api/profiles/{french_id}/activate")
		assert activated.status_code == 200
		activated_payload = cast(dict[str, object], activated.json())
		assert activated_payload["is_active"] is True
		state = cast(dict[str, object], client.get("/api/story").json())
		assert state["target_lang"] == "fr"
		assert state["direction"] == "rtl"
		assert store.settings.target_lang == "fr"
		assert store.settings.ai_key == "french-key"

		deleted = client.delete(f"/api/profiles/{french_id}")
		assert deleted.status_code == 200
		remaining = cast(list[dict[str, object]], deleted.json())
		assert len(remaining) == 1
		assert remaining[0]["name"] == "Default"
		assert remaining[0]["is_active"] is True
		assert "ai_key" not in remaining[0]
		restored = cast(dict[str, object], client.get("/api/story").json())
		assert restored["target_lang"] == "es"
		assert restored["direction"] == "ltr"
		assert store.settings.target_lang == "es"
		assert store.settings.direction == "ltr"


def test_deleting_sole_active_profile_reseeds_default(settings: Settings) -> None:
	app = create_app(settings)
	with TestClient(app, base_url="http://127.0.0.1") as client:
		profiles = cast(list[dict[str, object]], client.get("/api/profiles").json())
		default_id = cast(int, profiles[0]["id"])
		deleted = client.delete(f"/api/profiles/{default_id}")
		assert deleted.status_code == 200
		remaining = cast(list[dict[str, object]], deleted.json())
		assert len(remaining) == 1
		assert remaining[0]["name"] == "Default"
		assert remaining[0]["is_active"] is True
		assert remaining[0]["has_key"] is False
		assert remaining[0]["target_lang"] == "es"
