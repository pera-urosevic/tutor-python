from pathlib import Path
from typing import cast

import pytest
from fastapi.testclient import TestClient

from backend.config import Settings
from backend.db import Database
from backend.schemas import SentenceDraft, StoryDraft, WordDraft
from backend.web import service
from backend.web.app import create_app
from backend.web.service import StoryGenerator


def _seed_story(
	settings: Settings,
	title: str,
	target_lang: str,
	native_lang: str,
	audio: bytes | None = None,
) -> tuple[int, int]:
	draft = StoryDraft(
		title=title,
		target_lang=target_lang,
		native_lang=native_lang,
		sentences=[
			SentenceDraft(
				text="Hola.",
				words=[WordDraft(surface="Hola.", normalized="hola", gloss=None)],
			)
		],
	)
	with Database(Path(settings.db_path)) as database:
		saved = database.save_story(draft)
		sentence_id = saved.sentence_ids[0]
		if audio is not None:
			database.put_audio(sentence_id, audio)
	return saved.id, sentence_id


def test_delete_resolves_by_id_any_pair_and_never_generates(
	settings: Settings,
	monkeypatch: pytest.MonkeyPatch,
) -> None:
	active_id, active_sentence = _seed_story(settings, "Activo", "es", "en", b"active")
	foreign_id, foreign_sentence = _seed_story(settings, "Ajeno", "fr", "en", b"foreign")

	def fail_generate(_settings: Settings, _topic: str | None = None) -> None:
		raise AssertionError("delete must not generate stories")

	def fail_lookup(*_args: object) -> None:
		raise AssertionError("delete must not call the LLM")

	monkeypatch.setattr(service.chains, "generate_story", fail_generate)
	monkeypatch.setattr(service.chains, "lookup_gloss", fail_lookup)
	app = create_app(settings)
	generator = cast(StoryGenerator, app.state.generator)
	with TestClient(app, base_url="http://127.0.0.1") as client:
		foreign_deleted = client.post(
			"/api/story/delete",
			json={"story_id": foreign_id},
		)
		assert foreign_deleted.status_code == 200
		foreign_payload = cast(dict[str, object], foreign_deleted.json())
		assert foreign_payload["state"] == "ready"
		assert foreign_payload["selected_story_id"] == active_id
		assert cast(dict[str, object], foreign_payload["story"])["id"] == active_id
		stories = cast(list[dict[str, object]], foreign_payload["stories"])
		assert [story["id"] for story in stories] == [active_id]
		assert generator.status == "idle"
		with Database(Path(settings.db_path)) as database:
			assert database.get_story(foreign_id) is None
			assert database.get_audio(foreign_sentence) is None
			assert database.has_audio(foreign_sentence) is False
			assert database.has_audio(active_sentence) is True

		active_deleted = client.post(
			"/api/story/delete",
			json={"story_id": active_id},
		)
		assert active_deleted.status_code == 200
		active_payload = cast(dict[str, object], active_deleted.json())
		assert active_payload["state"] == "idle"
		assert active_payload["story"] is None
		assert active_payload["selected_story_id"] is None
		assert active_payload["stories"] == []

		missing_deleted = client.post("/api/story/delete", json={"story_id": 9999})
		assert missing_deleted.status_code == 200
		assert cast(dict[str, object], missing_deleted.json())["state"] == "idle"
		with Database(Path(settings.db_path)) as database:
			assert database.list_stories("es", "en") == []
	assert generator.status == "idle"


def test_missing_ai_config_returns_400_for_llm_endpoints_but_delete_still_works(
	settings: Settings,
) -> None:
	no_ai = settings.model_copy(update={"ai_url": "", "ai_key": ""})
	story_id, _ = _seed_story(no_ai, "Activo", "es", "en")
	app = create_app(no_ai)
	generator = cast(StoryGenerator, app.state.generator)
	with TestClient(app, base_url="http://127.0.0.1") as client:
		regenerate = client.post("/api/story/regenerate", json={"topic": "x"})
		assert regenerate.status_code == 400
		assert "ai_url" in cast(str, regenerate.json()["detail"])
		assert "ai_key" in cast(str, regenerate.json()["detail"])

		upload = client.post(
			"/api/story/upload",
			files={"story_file": ("cuento.txt", b"Hola.", "text/plain")},
		)
		assert upload.status_code == 400
		assert "ai_url" in cast(str, upload.json()["detail"])

		translation = client.post(
			"/api/translation/check",
			json={"translation": "Hello."},
		)
		assert translation.status_code == 400
		assert "ai_url" in cast(str, translation.json()["detail"])
		assert generator.status == "idle"

		deleted = client.post("/api/story/delete", json={"story_id": story_id})
		assert deleted.status_code == 200
		assert cast(dict[str, object], deleted.json())["state"] == "idle"
