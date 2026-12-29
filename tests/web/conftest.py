from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend import audio, chains
from backend.config import Settings
from backend.schemas import StoryPayload
from backend.web.app import create_app


@pytest.fixture(autouse=True)
def _mock_story_generation(monkeypatch: pytest.MonkeyPatch) -> None:
	def fake_generate(settings: Settings, topic: str | None = None) -> StoryPayload:
		return StoryPayload(
			title="Generated story",
			target_lang=settings.target_lang,
			native_lang=settings.native_lang,
			sentences=[],
		)

	monkeypatch.setattr(chains, "generate_story", fake_generate)


@pytest.fixture(autouse=True)
def _mock_sentence_audio(monkeypatch: pytest.MonkeyPatch) -> None:
	def fake_synthesize(text: str, lang: str, voice: str) -> bytes:
		return f"ogg:{lang}:{voice}:{text}".encode()

	monkeypatch.setattr(audio, "synthesize_sentence", fake_synthesize)


@pytest.fixture
def client(tmp_path: Path) -> Iterator[TestClient]:
	settings = Settings(
		db_path=str(tmp_path / "tutor.db"),
		ai_url="http://127.0.0.1:1234/v1",
		ai_key="test-key",
	)
	with TestClient(create_app(settings)) as test_client:
		yield test_client
