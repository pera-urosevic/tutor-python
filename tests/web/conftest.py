from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.web.app import create_app


@pytest.fixture
def client(tmp_path: Path) -> Iterator[TestClient]:
	settings = Settings(
		db_path=str(tmp_path / "tutor.db"),
		cache_dir=str(tmp_path / "cache"),
	)
	with TestClient(create_app(settings)) as test_client:
		yield test_client
