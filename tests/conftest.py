from collections.abc import Iterator
from pathlib import Path

import pytest

from app.db import Database


@pytest.fixture
def db(tmp_path: Path) -> Iterator[Database]:
	database = Database(tmp_path / "tutor.db")
	yield database
	database.close()
