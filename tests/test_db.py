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
		assert row[0] == 4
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
	assert row[0] == 4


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
		assert row[0] == 4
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


def _settings(
	target_lang: str = "es", ai_key: str = "secret-key", voice: str = "default"
) -> Settings:
	return Settings(
		target_lang=target_lang,
		native_lang="en",
		direction="ltr",
		level="intermediate",
		lookup_url="https://example.com/?text={word}",
		chat_model="gemma4",
		voice=voice,
		ai_url="http://localhost:8080/v1",
		ai_key=ai_key,
		llm_timeout=120.0,
		db_path="/tmp/tutor.db",
	)


def test_creates_profiles_table(db: Database) -> None:
	rows = db.connection.execute("SELECT name FROM sqlite_master WHERE type = 'table'").fetchall()
	assert "profiles" in {row[0] for row in rows}


def test_fresh_database_has_v3_profiles_voice_column(db: Database) -> None:
	columns = {
		row[1]: row for row in db.connection.execute("PRAGMA table_info(profiles)").fetchall()
	}
	assert "voice" in columns
	assert columns["voice"][2] == "TEXT"
	assert columns["voice"][3] == 1
	assert columns["voice"][4] == "'default'"


def test_fresh_database_reports_migration_from_zero(db: Database) -> None:
	assert db.migrated_from == 0


def test_v1_database_migrates_and_keeps_stories(tmp_path: Path) -> None:
	path = tmp_path / "tutor.db"
	legacy = Database(path)
	legacy.save_story(_story())
	legacy.connection.execute("DROP INDEX profiles_single_active")
	legacy.connection.execute("DROP TABLE profiles")
	legacy.connection.execute("DROP TABLE audio")
	legacy.connection.execute("PRAGMA user_version = 1")
	legacy.connection.commit()
	legacy.close()

	migrated = Database(path)
	try:
		assert migrated.migrated_from == 1
		assert migrated.connection.execute("PRAGMA user_version").fetchone() == (4,)
		assert migrated.latest_story() == _story()
		seeded = migrated.seed_profile(_settings())
		assert seeded is not None
		assert seeded.name == "Default"
		assert seeded.is_active is True
		assert seeded.voice == "default"
		profiles = migrated.list_profiles()
		assert len(profiles) == 1
		assert profiles[0].is_active is True
	finally:
		migrated.close()


def test_v2_database_migrates_existing_profiles_to_v3_with_default_voice(
	tmp_path: Path,
) -> None:
	path = tmp_path / "tutor.db"
	legacy = sqlite3.connect(path)
	legacy.executescript(
		"""
CREATE TABLE stories (
	id INTEGER PRIMARY KEY,
	title TEXT NOT NULL,
	target_lang TEXT NOT NULL,
	native_lang TEXT NOT NULL,
	payload_json TEXT NOT NULL,
	created_at TEXT NOT NULL
);

CREATE TABLE glosses (
	target_lang TEXT NOT NULL,
	native_lang TEXT NOT NULL,
	token TEXT NOT NULL,
	context_hash TEXT NOT NULL,
	lemma TEXT NOT NULL,
	translation TEXT NOT NULL,
	pos TEXT NOT NULL,
	PRIMARY KEY (target_lang, native_lang, token, context_hash)
);

CREATE TABLE profiles (
	id INTEGER PRIMARY KEY,
	name TEXT NOT NULL UNIQUE,
	is_active INTEGER NOT NULL DEFAULT 0 CHECK (is_active IN (0, 1)),
	target_lang TEXT NOT NULL,
	native_lang TEXT NOT NULL,
	direction TEXT NOT NULL,
	level TEXT NOT NULL,
	lookup_url TEXT NOT NULL,
	chat_model TEXT NOT NULL,
	ai_url TEXT NOT NULL,
	ai_key TEXT NOT NULL,
	llm_timeout REAL NOT NULL
);

CREATE UNIQUE INDEX profiles_single_active ON profiles (is_active) WHERE is_active = 1;

INSERT INTO profiles
	(name, is_active, target_lang, native_lang, direction, level, lookup_url,
	 chat_model, ai_url, ai_key, llm_timeout)
VALUES
	('Default', 1, 'es', 'en', 'ltr', 'intermediate',
	 'https://example.com/?text={word}', 'gemma4', 'http://localhost:8080/v1',
	 'secret-key', 120.0);

PRAGMA user_version = 2;
"""
	)
	legacy.commit()
	legacy.close()

	migrated = Database(path)
	try:
		assert migrated.migrated_from == 2
		assert migrated.connection.execute("PRAGMA user_version").fetchone() == (4,)
		profiles = migrated.list_profiles()
		assert len(profiles) == 1
		assert profiles[0].name == "Default"
		assert profiles[0].voice == "default"
		assert migrated.seed_profile(_settings()) is None
	finally:
		migrated.close()


def test_v3_database_migrates_audio_table_and_keeps_existing_rows(tmp_path: Path) -> None:
	path = tmp_path / "tutor.db"
	current = Database(path)
	story_id = current.save_story(_story())
	current.create_profile("Default", _settings(), active=True)
	current.connection.execute("DROP TABLE audio")
	current.connection.execute("PRAGMA user_version = 3")
	current.connection.commit()
	current.close()

	migrated = Database(path)
	try:
		assert migrated.migrated_from == 3
		assert migrated.connection.execute("PRAGMA user_version").fetchone() == (4,)
		assert migrated.latest_story() == _story()
		assert migrated.get_audio(story_id, 0) is None
		assert migrated.list_profiles()[0].voice == "default"
	finally:
		migrated.close()


def test_save_story_returns_the_new_story_id(db: Database) -> None:
	story_id = db.save_story(_story())

	assert story_id > 0
	assert [summary.id for summary in db.list_stories()] == [story_id]


def test_audio_round_trip_and_missing_rows(db: Database) -> None:
	story_id = db.save_story(_story())

	db.put_audio(story_id, 0, b"ogg-zero")
	db.put_audio(story_id, 1, b"ogg-one")

	assert db.get_audio(story_id, 0) == b"ogg-zero"
	assert db.get_audio(story_id, 1) == b"ogg-one"
	assert db.get_audio(story_id, 2) is None
	assert db.get_audio(story_id + 1, 0) is None


def test_put_audio_replaces_existing_row(db: Database) -> None:
	story_id = db.save_story(_story())
	db.put_audio(story_id, 0, b"first")
	db.put_audio(story_id, 0, b"replacement")

	assert db.get_audio(story_id, 0) == b"replacement"


def test_delete_story_deletes_only_that_storys_audio(db: Database) -> None:
	first_id = db.save_story(_story("primero"))
	second_id = db.save_story(_story("segundo"))
	db.put_audio(first_id, 0, b"first-audio")
	db.put_audio(second_id, 0, b"second-audio")

	assert db.delete_story(first_id) is True

	assert db.get_audio(first_id, 0) is None
	assert db.get_audio(second_id, 0) == b"second-audio"


def test_audio_read_errors_are_logged_not_raised(
	db: Database, caplog: pytest.LogCaptureFixture
) -> None:
	db.connection.close()
	with caplog.at_level(logging.ERROR, logger="backend.db"):
		assert db.get_audio(1, 0) is None
	assert "SQLite error" in caplog.text


def test_second_active_profile_raises(db: Database) -> None:
	db.create_profile("Default", _settings(), active=True)
	other = db.create_profile("Other", _settings())
	with pytest.raises(sqlite3.IntegrityError):
		db.connection.execute("UPDATE profiles SET is_active = 1 WHERE id = ?", (other.id,))
	db.connection.rollback()


def test_profile_round_trip(db: Database) -> None:
	created = db.create_profile("Default", _settings(), active=True)
	assert created.id > 0
	assert created.name == "Default"
	assert created.is_active is True
	assert db.list_profiles() == [created]
	assert db.get_profile(created.id) == created
	assert db.active_profile() == created

	assert created.voice == "default"

	updated = db.update_profile(created.id, "Renamed", _settings(target_lang="fr", voice="fr_FR"))
	assert updated is not None
	assert updated.id == created.id
	assert updated.name == "Renamed"
	assert updated.target_lang == "fr"
	assert updated.voice == "fr_FR"
	assert updated.is_active is True

	assert db.activate_profile(created.id) == updated
	assert db.delete_profile(created.id) is True
	assert db.list_profiles() == []
	assert db.get_profile(created.id) is None
	assert db.delete_profile(created.id) is False


def test_update_missing_profile_returns_none(db: Database) -> None:
	assert db.update_profile(999, "Missing", _settings()) is None


def test_duplicate_profile_name_raises(db: Database) -> None:
	db.create_profile("Default", _settings(), active=True)
	with pytest.raises(sqlite3.IntegrityError):
		db.create_profile("Default", _settings())


def test_activate_profile_keeps_single_active(db: Database) -> None:
	first = db.create_profile("First", _settings(), active=True)
	second = db.create_profile("Second", _settings())

	activated = db.activate_profile(second.id)

	assert activated == db.get_profile(second.id)
	assert activated is not None
	assert activated.is_active is True
	assert [profile.name for profile in db.list_profiles() if profile.is_active] == ["Second"]
	reloaded = db.get_profile(first.id)
	assert reloaded is not None
	assert reloaded.is_active is False


def test_create_active_profile_deactivates_previous(db: Database) -> None:
	db.create_profile("First", _settings(), active=True)
	db.create_profile("Second", _settings(), active=True)
	assert [profile.name for profile in db.list_profiles() if profile.is_active] == ["Second"]


def test_activate_missing_profile_returns_none(db: Database) -> None:
	assert db.activate_profile(999) is None


def test_seed_profile_imports_legacy_config_once(db: Database) -> None:
	assert db.migrated_from == 0
	seeded = db.seed_profile(_settings())
	assert seeded is not None
	assert seeded.name == "Default"
	assert seeded.is_active is True
	assert db.seed_profile(_settings(target_lang="fr")) is None
	assert [profile.target_lang for profile in db.list_profiles()] == ["es"]


def test_seed_profile_skips_already_migrated_database(tmp_path: Path) -> None:
	path = tmp_path / "tutor.db"
	Database(path).close()
	database = Database(path)
	try:
		assert database.migrated_from == 4
		assert database.seed_profile(_settings()) is None
		assert database.list_profiles() == []
	finally:
		database.close()


def test_ensure_default_profile_recreates_after_deleting_all(db: Database) -> None:
	profile = db.create_profile("Default", _settings(), active=True)
	db.delete_profile(profile.id)

	recreated = db.ensure_default_profile(_settings())

	assert recreated.name == "Default"
	assert recreated.is_active is True
	assert db.list_profiles() == [recreated]


def test_ensure_default_profile_keeps_existing(db: Database) -> None:
	existing = db.create_profile("Work", _settings(), active=True)
	assert db.ensure_default_profile(_settings()) == existing
	assert len(db.list_profiles()) == 1


def test_profile_to_settings_keeps_db_path(db: Database) -> None:
	profile = db.create_profile("Work", _settings(voice="en_GB"), active=True)

	settings = profile.to_settings("/tmp/other.db")

	assert settings.target_lang == "es"
	assert settings.ai_key == "secret-key"
	assert settings.voice == "en_GB"
	assert settings.db_path == "/tmp/other.db"


def test_profile_key_is_hidden_from_repr(db: Database) -> None:
	profile = db.create_profile("Work", _settings(), active=True)
	assert "secret-key" not in repr(profile)


def test_profile_read_errors_are_logged_not_raised(
	db: Database, caplog: pytest.LogCaptureFixture
) -> None:
	db.connection.close()
	with caplog.at_level(logging.ERROR, logger="backend.db"):
		assert db.list_profiles() == []
		assert db.get_profile(1) is None
		assert db.active_profile() is None
		assert db.delete_profile(1) is False
		assert db.activate_profile(1) is None
	assert caplog.text.count("SQLite error") == 5
