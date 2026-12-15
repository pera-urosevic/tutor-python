from unittest.mock import MagicMock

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
	db: Database, monkeypatch: pytest.MonkeyPatch
) -> None:
	settings = Settings()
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

	result = lookup_missing_gloss(settings, db, SENTENCE_TEXT, TOKEN)

	assert result == make_gloss()
	assert calls == [(SENTENCE_TEXT, TOKEN)]


def test_build_chat_model_is_reused_for_equal_settings(
	monkeypatch: pytest.MonkeyPatch,
) -> None:
	init = MagicMock()
	monkeypatch.setattr(chains, "init_chat_model", init)

	first = chains.build_chat_model(
		Settings(chat_model="reuse-test", ai_url="http://127.0.0.1:9/v1", ai_key="secret")
	)
	second = chains.build_chat_model(
		Settings(chat_model="reuse-test", ai_url="http://127.0.0.1:9/v1", ai_key="secret")
	)

	assert first is second
	assert init.call_count == 1
