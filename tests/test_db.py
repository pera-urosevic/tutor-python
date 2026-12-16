import logging
import sqlite3
from pathlib import Path

import pytest

from backend import chains
from backend.config import Settings
from backend.db import BUSY_TIMEOUT_MS, Database
from backend.schemas import SentencePayload, StoryPayload, WordGloss
from backend.text import normalize
from backend.web.service import gloss_story


def _story(
	title: str = "El gato", target_lang: str = "es", native_lang: str = "en"
) -> StoryPayload:
	return StoryPayload(
		title=title,
		target_lang=target_lang,
		native_lang=native_lang,
		sentences=[
			SentencePayload(
				text="El gato duerme.",
				glosses=[
					WordGloss(surface="El", lemma="el", translation="the", pos="DET"),
					WordGloss(surface="gato", lemma="gato", translation="cat", pos="NOUN"),
				],
			)
		],
	)


def _gloss() -> WordGloss:
	return WordGloss(surface="corre", lemma="correr", translation="runs", pos="VERB")


def test_creates_expected_tables(db: Database) -> None:
	rows = db.connection.execute("SELECT name FROM sqlite_master WHERE type = 'table'").fetchall()
	names = {row[0] for row in rows}
	assert {"stories", "glosses"} <= names


def test_creates_missing_parent_directory(tmp_path: Path) -> None:
	database = Database(tmp_path / "nested" / "tutor.db")
	try:
		row = database.connection.execute("PRAGMA user_version").fetchone()
		assert row is not None
		assert row[0] == 1
	finally:
		database.close()


def test_enables_wal_and_busy_timeout(db: Database) -> None:
	journal_mode = db.connection.execute("PRAGMA journal_mode").fetchone()
	busy_timeout = db.connection.execute("PRAGMA busy_timeout").fetchone()
	assert journal_mode == ("wal",)
	assert busy_timeout == (BUSY_TIMEOUT_MS,)


def test_sets_user_version(db: Database) -> None:
	row = db.connection.execute("PRAGMA user_version").fetchone()
	assert row is not None
	assert row[0] == 1


def test_reopening_keeps_data_and_version(tmp_path: Path) -> None:
	path = tmp_path / "tutor.db"
	first = Database(path)
	first.save_story(_story())
	first.close()
	second = Database(path)
	try:
		assert second.latest_story() == _story()
		row = second.connection.execute("PRAGMA user_version").fetchone()
		assert row is not None
		assert row[0] == 1
	finally:
		second.close()


def test_invalid_database_file_raises_and_closes_connection(
	tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
	broken = tmp_path / "broken.db"
	broken.write_bytes(b"this is not a sqlite database")
	opened: list[sqlite3.Connection] = []
	real_connect = sqlite3.connect

	def tracking_connect(database: Path) -> sqlite3.Connection:
		connection = real_connect(database)
		opened.append(connection)
		return connection

	monkeypatch.setattr("backend.db.sqlite3.connect", tracking_connect)
	with pytest.raises(sqlite3.DatabaseError, match="file is not a database"):
		Database(broken)

	assert len(opened) == 1
	with pytest.raises(sqlite3.ProgrammingError):
		opened[0].execute("SELECT 1")


def test_close_releases_connection(tmp_path: Path) -> None:
	database = Database(tmp_path / "tutor.db")
	database.close()
	with pytest.raises(sqlite3.ProgrammingError):
		database.connection.execute("SELECT 1")


def test_latest_story_is_none_initially(db: Database) -> None:
	assert db.latest_story() is None


def test_story_round_trip(db: Database) -> None:
	db.save_story(_story())
	assert db.latest_story() == _story()


def test_latest_story_returns_newest(db: Database) -> None:
	db.save_story(_story("primero"))
	db.save_story(_story("segundo"))
	latest = db.latest_story()
	assert latest is not None
	assert latest.title == "segundo"


def test_gloss_round_trip(db: Database) -> None:
	db.put_gloss("es", "en", "corre", "ctx1", _gloss())
	assert db.get_gloss("es", "en", "corre", "ctx1") == _gloss()


def test_gloss_misses_for_different_context(db: Database) -> None:
	db.put_gloss("es", "en", "corre", "ctx1", _gloss())
	assert db.get_gloss("es", "en", "corre", "ctx2") is None


def test_put_gloss_replaces_existing(db: Database) -> None:
	db.put_gloss("es", "en", "corre", "ctx1", _gloss())
	replacement = WordGloss(surface="corre", lemma="correr", translation="is running", pos="VERB")
	db.put_gloss("es", "en", "corre", "ctx1", replacement)
	stored = db.get_gloss("es", "en", "corre", "ctx1")
	assert stored is not None
	assert stored.translation == "is running"


def test_pronunciation_is_not_persisted(db: Database) -> None:
	gloss = WordGloss(
		surface="corre",
		lemma="correr",
		translation="runs",
		pos="VERB",
		pronunciation="KOH-rreh",
	)
	db.put_gloss("es", "en", "corre", "ctx1", gloss)
	stored = db.get_gloss("es", "en", "corre", "ctx1")
	assert stored is not None
	assert stored.pronunciation is None


def test_read_error_is_logged_not_raised(db: Database, caplog: pytest.LogCaptureFixture) -> None:
	db.connection.close()
	with caplog.at_level(logging.ERROR, logger="backend.db"):
		assert db.get_gloss("es", "en", "corre", "ctx1") is None
		assert db.latest_story() is None
	assert caplog.text.count("SQLite error") == 2


def test_write_errors_propagate(db: Database) -> None:
	db.connection.close()
	with pytest.raises(sqlite3.ProgrammingError):
		db.save_story(_story())
	with pytest.raises(sqlite3.ProgrammingError):
		db.put_gloss("es", "en", "corre", "ctx1", _gloss())


def test_locked_write_surfaces_error(tmp_path: Path) -> None:
	path = tmp_path / "tutor.db"
	database = Database(path)
	blocker = sqlite3.connect(path)
	try:
		database.connection.execute("PRAGMA busy_timeout = 100")
		blocker.execute("BEGIN IMMEDIATE")
		with pytest.raises(sqlite3.OperationalError, match="locked"):
			database.save_story(_story())
		with pytest.raises(sqlite3.OperationalError, match="locked"):
			database.put_gloss("es", "en", "corre", "ctx1", _gloss())
	finally:
		blocker.rollback()
		blocker.close()
		database.close()


def test_list_stories_is_newest_first(db: Database) -> None:
	db.save_story(_story("primero"))
	db.save_story(_story("segundo"))

	summaries = db.list_stories()

	assert [summary.title for summary in summaries] == ["segundo", "primero"]
	assert [summary.id for summary in summaries] == sorted(
		(summary.id for summary in summaries), reverse=True
	)
	assert all(summary.created_at for summary in summaries)


def test_list_stories_is_empty_initially(db: Database) -> None:
	assert db.list_stories() == []


def test_latest_story_returns_newest_matching_language(db: Database) -> None:
	db.save_story(_story("Spanish", target_lang="es", native_lang="en"))
	db.save_story(_story("French", target_lang="fr", native_lang="en"))

	assert db.latest_story() == _story("French", target_lang="fr", native_lang="en")
	assert db.latest_story("es", "en") == _story("Spanish")
	assert db.latest_story("es", "fr") is None


def test_list_stories_filters_by_language(db: Database) -> None:
	db.save_story(_story("Spanish", target_lang="es", native_lang="en"))
	db.save_story(_story("French", target_lang="fr", native_lang="en"))

	assert [summary.title for summary in db.list_stories("es", "en")] == ["Spanish"]
	assert [summary.title for summary in db.list_stories("fr", "en")] == ["French"]
	assert db.list_stories("de", "en") == []
	assert [summary.title for summary in db.list_stories()] == ["French", "Spanish"]


def test_get_story_by_id(db: Database) -> None:
	db.save_story(_story("primero"))
	db.save_story(_story("segundo"))
	newest_id = db.list_stories()[0].id

	assert db.get_story(newest_id) == _story("segundo")


def test_get_missing_story_returns_none(db: Database) -> None:
	assert db.get_story(999) is None


def test_delete_story_removes_only_the_chosen_row(db: Database) -> None:
	db.save_story(_story("primero"))
	db.save_story(_story("segundo"))
	oldest_id = db.list_stories()[1].id

	assert db.delete_story(oldest_id) is True

	assert [summary.title for summary in db.list_stories()] == ["segundo"]
	assert db.latest_story() == _story("segundo")


def test_delete_missing_story_returns_false(db: Database) -> None:
	assert db.delete_story(999) is False


def test_gloss_story_reuses_one_database(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
	settings = Settings(db_path=str(tmp_path / "tutor.db"))
	databases: list[Database] = []

	def fake_lookup(
		_settings: Settings, database: Database, _sentence: str, token: str
	) -> WordGloss:
		databases.append(database)
		return WordGloss(surface=token, lemma=token, translation="x", pos="noun")

	monkeypatch.setattr(chains, "lookup_gloss", fake_lookup)
	story = StoryPayload(
		title="T",
		target_lang="es",
		native_lang="en",
		sentences=[SentencePayload(text="uno dos tres.", glosses=[])],
	)

	gloss_story(settings, story)

	assert len(databases) == 3
	assert all(database is databases[0] for database in databases)


def test_story_collection_errors_are_logged_not_raised(
	db: Database, caplog: pytest.LogCaptureFixture
) -> None:
	db.connection.close()
	with caplog.at_level(logging.ERROR, logger="backend.db"):
		assert db.list_stories() == []
		assert db.get_story(1) is None
		assert db.delete_story(1) is False
	assert caplog.text.count("SQLite error") == 3


def test_random_gloss_tokens_filters_dedupes_excludes_and_limits(db: Database) -> None:
	for token in ("casa", "Casa.", "corre.", "perro", "gato", "mesa", "silla"):
		db.put_gloss(
			"es",
			"en",
			token,
			"ctx",
			WordGloss(surface=token, lemma=token, translation="x", pos="NOUN"),
		)
	db.put_gloss(
		"fr",
		"en",
		"chat",
		"ctx",
		WordGloss(surface="chat", lemma="chat", translation="cat", pos="NOUN"),
	)
	db.put_gloss(
		"es",
		"fr",
		"fromage",
		"ctx",
		WordGloss(surface="fromage", lemma="fromage", translation="cheese", pos="NOUN"),
	)

	limited = db.random_gloss_tokens("es", "en", {"corre"}, 3)
	all_tokens = db.random_gloss_tokens("es", "en", {"corre"}, 10)

	assert len(limited) == 3
	assert len({normalize(token) for token in limited}) == 3
	assert {normalize(token) for token in limited} <= {"casa", "perro", "gato", "mesa", "silla"}
	assert len(all_tokens) == 5
	assert {normalize(token) for token in all_tokens} == {
		"casa",
		"perro",
		"gato",
		"mesa",
		"silla",
	}
