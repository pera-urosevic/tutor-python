from pathlib import Path

import pytest

from backend import chains
from backend.config import Settings
from backend.db import Database
from backend.schemas import WordGloss
from backend.web.service import lookup_missing_gloss

SENTENCE_TEXT = "Hola mundo"
TOKEN = "mundo"


def make_gloss() -> WordGloss:
	return WordGloss(surface=TOKEN, lemma="mundo", translation="world", pos="noun")


def test_lookup_missing_gloss_delegates_without_cache_access(
	tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
	settings = Settings(db_path=str(tmp_path / "tutor.db"))
	calls: list[tuple[str, str]] = []

	def fake_lookup(
		_settings: Settings, _database: Database, sentence: str, token: str
	) -> WordGloss:
		calls.append((sentence, token))
		return make_gloss()

	def fail_cache(*_args: object, **_kwargs: object) -> None:
		raise AssertionError("lookup_missing_gloss must not access the gloss cache")

	monkeypatch.setattr(chains, "lookup_gloss", fake_lookup)
	monkeypatch.setattr(Database, "get_gloss", fail_cache)
	monkeypatch.setattr(Database, "put_gloss", fail_cache)

	result = lookup_missing_gloss(settings, SENTENCE_TEXT, TOKEN)

	assert result == make_gloss()
	assert calls == [(SENTENCE_TEXT, TOKEN)]
