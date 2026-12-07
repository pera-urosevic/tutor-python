import wave
from collections.abc import Iterator
from pathlib import Path
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

from app.audio import cache_path
from app.config import Settings
from app.db import Database
from app.schemas import SentencePayload, StoryPayload
from app.web import service
from app.web.app import create_app
from app.web.service import AUDIO_ERROR_TEXT

TEXT = "hola"


def make_settings(tmp_path: Path) -> Settings:
	return Settings(db_path=str(tmp_path / "tutor.db"), cache_dir=str(tmp_path / "cache"))


def make_story() -> StoryPayload:
	return StoryPayload(
		title="Saludos",
		target_lang="es",
		native_lang="en",
		sentences=[SentencePayload(text="Hola mundo.", glosses=[])],
	)


def write_wav(path: Path) -> Path:
	path.parent.mkdir(parents=True, exist_ok=True)
	with wave.open(str(path), "wb") as wav_file:
		wav_file.setnchannels(1)
		wav_file.setsampwidth(2)
		wav_file.setframerate(16000)
		wav_file.writeframes(b"\x00\x00" * 8)
	return path


@pytest.fixture
def settings(tmp_path: Path) -> Settings:
	return make_settings(tmp_path)


@pytest.fixture
def client(settings: Settings) -> Iterator[TestClient]:
	with TestClient(create_app(settings)) as test_client:
		yield test_client


def cached_wav(settings: Settings) -> Path:
	return cache_path(settings.cache_dir, TEXT, settings.piper_voice, "piper")


def fail_synthesize(*_args: object, **_kwargs: object) -> Path:
	raise AssertionError("synthesize must not be called when the WAV is cached")


def test_cached_wav_is_served_without_synthesis(
	client: TestClient, settings: Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
	path = write_wav(cached_wav(settings))
	monkeypatch.setattr(service, "synthesize", fail_synthesize)

	response = client.get("/audio", params={"text": TEXT})

	assert response.status_code == 200
	assert response.headers["content-type"] == "audio/wav"
	assert response.content == path.read_bytes()


def test_cache_miss_synthesizes_once_and_serves(
	client: TestClient, settings: Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
	path = write_wav(Path(settings.cache_dir) / "generated.wav")
	synthesize = MagicMock(return_value=path)
	monkeypatch.setattr(service, "synthesize", synthesize)

	response = client.get("/audio", params={"text": TEXT})

	assert response.status_code == 200
	assert response.headers["content-type"] == "audio/wav"
	assert response.content == path.read_bytes()
	synthesize.assert_called_once_with(
		TEXT,
		model=settings.piper_model,
		voice=settings.piper_voice,
		cache_dir=settings.cache_dir,
	)


def test_synthesis_failure_returns_message(
	client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
	def boom(*_args: object, **_kwargs: object) -> None:
		raise RuntimeError("piper down")

	monkeypatch.setattr(service, "synthesize", boom)

	response = client.get("/audio", params={"text": TEXT})

	assert response.status_code == 503
	assert AUDIO_ERROR_TEXT in response.text


def test_unavailable_synthesis_returns_message(
	client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
	monkeypatch.setattr(service, "synthesize", MagicMock(return_value=None))

	response = client.get("/audio", params={"text": TEXT})

	assert response.status_code == 503
	assert AUDIO_ERROR_TEXT in response.text


def test_empty_text_returns_400(client: TestClient) -> None:
	response = client.get("/audio", params={"text": ""})

	assert response.status_code == 400


def test_whitespace_text_returns_400(client: TestClient) -> None:
	response = client.get("/audio", params={"text": "   "})

	assert response.status_code == 400


def test_served_script_contains_audio_playback(client: TestClient) -> None:
	response = client.get("/static/app.js")

	assert response.status_code == 200
	assert "/audio?text=" in response.text
	assert 'getElementById("pronunciation")' in response.text


def test_story_page_has_hidden_audio_element(client: TestClient, settings: Settings) -> None:
	database = Database(Path(settings.db_path))
	try:
		database.save_story(make_story())
	finally:
		database.close()

	response = client.get("/")

	assert response.status_code == 200
	assert '<audio id="pronunciation" hidden></audio>' in response.text
