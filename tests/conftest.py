from collections.abc import Iterator
from pathlib import Path

import pytest

from backend.config import Settings
from backend.db import Database


@pytest.fixture
def database(tmp_path: Path) -> Iterator[Database]:
	with Database(tmp_path / "tutor.db") as db:
		yield db


@pytest.fixture
def settings(tmp_path: Path) -> Settings:
	return Settings(
		db_path=str(tmp_path / "tutor.db"),
		ai_url="http://127.0.0.1:1234/v1",
		ai_key="test-key",
	)
