from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import chains
from app.config import Settings
from app.schemas import StoryPayload
from app.web.app import create_app


@pytest.fixture(autouse=True)
def _mock_story_generation(monkeypatch: pytest.MonkeyPatch) -> None:
	def fake_generate(settings: Settings) -> StoryPayload:
		return StoryPayload(
			title="Generated story",
			target_lang=settings.target_lang,
			native_lang=settings.native_lang,
			sentences=[],
		)

	monkeypatch.setattr(chains, "generate_story", fake_generate)


@pytest.fixture
def client(tmp_path: Path) -> Iterator[TestClient]:
	settings = Settings(
		db_path=str(tmp_path / "tutor.db"),
		cache_dir=str(tmp_path / "cache"),
	)
	with TestClient(create_app(settings)) as test_client:
		yield test_client
