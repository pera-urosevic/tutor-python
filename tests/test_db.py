import sqlite3
from pathlib import Path

import pytest

from backend.config import Settings
from backend.crypto import KEY_PREFIX
from backend.db import BUSY_TIMEOUT_MS, SCHEMA_VERSION, Database


def _table_names(database: Database) -> set[str]:
	rows: list[tuple[str]] = database.connection.execute(
		"SELECT name FROM sqlite_master WHERE type = 'table'"
	).fetchall()
	return {row[0] for row in rows}


def test_fresh_database_creates_normalized_schema_with_user_version(
	database: Database,
) -> None:
	assert _table_names(database) >= {
		"stories",
		"sentences",
		"words",
		"glosses",
		"profiles",
		"audio",
	}
	row: tuple[int] | None = database.connection.execute("PRAGMA user_version").fetchone()
	assert row == (SCHEMA_VERSION,)


def test_pragmas_enable_wal_foreign_keys_and_busy_timeout(database: Database) -> None:
	connection = database.connection
	journal: tuple[str] | None = connection.execute("PRAGMA journal_mode").fetchone()
	foreign_keys: tuple[int] | None = connection.execute("PRAGMA foreign_keys").fetchone()
	busy_timeout: tuple[int] | None = connection.execute("PRAGMA busy_timeout").fetchone()
	assert journal == ("wal",)
	assert foreign_keys == (1,)
	assert busy_timeout == (BUSY_TIMEOUT_MS,)


def test_schema_indexes_exist(database: Database) -> None:
	rows: list[tuple[str]] = database.connection.execute(
		"SELECT name FROM sqlite_master WHERE type = 'index'"
	).fetchall()
	indexes = {row[0] for row in rows}
	assert "stories_language_pair" in indexes
	assert "profiles_single_active" in indexes


def test_foreign_keys_reject_orphan_rows_and_cascade_deletes(database: Database) -> None:
	connection = database.connection
	with pytest.raises(sqlite3.IntegrityError):
		connection.execute(
			"INSERT INTO sentences (story_id, position, text) VALUES (?, ?, ?)",
			(999, 0, "orphan"),
		)
	connection.execute(
		"INSERT INTO stories (id, title, target_lang, native_lang, created_at)"
		" VALUES (?, ?, ?, ?, ?)",
		(1, "Title", "es", "en", "2026-01-01"),
	)
	connection.execute(
		"INSERT INTO sentences (id, story_id, position, text) VALUES (?, ?, ?, ?)",
		(10, 1, 0, "Hola."),
	)
	connection.execute(
		"INSERT INTO words (sentence_id, position, surface, normalized) VALUES (?, ?, ?, ?)",
		(10, 0, "Hola", "hola"),
	)
	connection.execute(
		"INSERT INTO audio (sentence_id, ogg) VALUES (?, ?)",
		(10, b"ogg"),
	)
	connection.execute("DELETE FROM stories WHERE id = ?", (1,))
	for table in ("sentences", "words", "audio"):
		row: tuple[int] | None = connection.execute(f"SELECT COUNT(*) FROM {table}").fetchone()
		assert row == (0,)


def test_reopening_database_is_idempotent(tmp_path: Path) -> None:
	db_path = tmp_path / "tutor.db"
	with Database(db_path):
		pass
	with Database(db_path) as reopened:
		row: tuple[int] | None = reopened.connection.execute("PRAGMA user_version").fetchone()
		assert row == (SCHEMA_VERSION,)
		assert _table_names(reopened) >= {
			"stories",
			"sentences",
			"words",
			"glosses",
			"profiles",
			"audio",
		}


def test_newer_schema_version_is_rejected(tmp_path: Path) -> None:
	db_path = tmp_path / "tutor.db"
	with Database(db_path) as database:
		database.connection.execute(f"PRAGMA user_version = {SCHEMA_VERSION + 1}")
	with pytest.raises(RuntimeError, match="Unsupported"):
		with Database(db_path):
			pass


def test_profile_crud_round_trip(database: Database, settings: Settings) -> None:
	created = database.create_profile("Study", settings)
	assert created.name == "Study"
	assert created.is_active is False
	assert created.target_lang == "es"
	assert created.ai_key == "test-key"
	assert created.has_key is True
	assert [profile.id for profile in database.list_profiles()] == [created.id]
	assert database.get_profile(created.id) == created

	updated_settings = settings.model_copy(
		update={"target_lang": "fr", "direction": "rtl", "level": "beginner"}
	)
	updated = database.update_profile(created.id, "French", updated_settings)
	assert updated is not None
	assert updated.id == created.id
	assert updated.name == "French"
	assert updated.target_lang == "fr"
	assert updated.direction == "rtl"
	assert updated.level == "beginner"
	assert updated.is_active is False
	assert database.update_profile(9999, "Missing", updated_settings) is None
	assert database.get_profile(9999) is None

	assert database.delete_profile(created.id) is True
	assert database.get_profile(created.id) is None
	assert database.delete_profile(created.id) is False


def test_duplicate_profile_name_is_rejected(database: Database, settings: Settings) -> None:
	database.create_profile("Study", settings)
	with pytest.raises(sqlite3.IntegrityError):
		database.create_profile("Study", settings)


def test_profile_key_is_encrypted_at_rest(database: Database, settings: Settings) -> None:
	profile = database.create_profile(
		"Secret", settings.model_copy(update={"ai_key": "super-secret"})
	)
	row: tuple[str] | None = database.connection.execute(
		"SELECT ai_key FROM profiles WHERE id = ?", (profile.id,)
	).fetchone()
	assert row is not None
	assert row[0].startswith(KEY_PREFIX)
	assert "super-secret" not in row[0]
	assert profile.ai_key == "super-secret"
	assert profile.has_key is True
	assert "super-secret" not in repr(profile)
	reloaded = database.get_profile(profile.id)
	assert reloaded is not None
	assert reloaded.ai_key == "super-secret"


def test_profile_update_keeps_key_when_empty_and_replaces_when_provided(
	database: Database, settings: Settings
) -> None:
	profile = database.create_profile(
		"Study", settings.model_copy(update={"ai_key": "first-secret"})
	)
	empty_key = settings.model_copy(update={"ai_key": "", "target_lang": "fr"})
	kept = database.update_profile(profile.id, "Study", empty_key)
	assert kept is not None
	assert kept.target_lang == "fr"
	assert kept.ai_key == "first-secret"
	row: tuple[str] | None = database.connection.execute(
		"SELECT ai_key FROM profiles WHERE id = ?", (profile.id,)
	).fetchone()
	assert row is not None
	assert row[0].startswith(KEY_PREFIX)
	assert "first-secret" not in row[0]

	rotated = database.update_profile(
		profile.id,
		"Study",
		empty_key.model_copy(update={"ai_key": "second-secret"}),
	)
	assert rotated is not None
	assert rotated.ai_key == "second-secret"
	row = database.connection.execute(
		"SELECT ai_key FROM profiles WHERE id = ?", (profile.id,)
	).fetchone()
	assert row is not None
	assert row[0].startswith(KEY_PREFIX)
	assert "second-secret" not in row[0]
	assert "first-secret" not in row[0]


def test_active_profile_is_single_and_switches(database: Database, settings: Settings) -> None:
	first = database.create_profile("First", settings, active=True)
	second = database.create_profile("Second", settings, active=True)
	assert first.is_active is True
	reloaded_first = database.get_profile(first.id)
	assert reloaded_first is not None
	assert reloaded_first.is_active is False
	assert second.is_active is True
	active = database.active_profile()
	assert active is not None
	assert active.id == second.id
	rows: list[tuple[int]] = database.connection.execute(
		"SELECT COUNT(*) FROM profiles WHERE is_active = 1"
	).fetchall()
	assert rows == [(1,)]

	switched = database.activate_profile(first.id)
	assert switched is not None
	assert switched.is_active is True
	active = database.active_profile()
	assert active is not None
	assert active.id == first.id
	assert database.activate_profile(9999) is None
	active = database.active_profile()
	assert active is not None
	assert active.id == first.id

	with pytest.raises(sqlite3.IntegrityError):
		database.connection.execute("UPDATE profiles SET is_active = 1")


def test_ensure_active_profile_seeds_and_reactivates_default(
	database: Database, settings: Settings
) -> None:
	defaults = Settings(db_path=settings.db_path)
	default = database.ensure_active_profile(defaults)
	assert default.name == "Default"
	assert default.is_active is True
	assert default.target_lang == "es"
	assert database.ensure_active_profile(defaults).id == default.id

	other = database.create_profile("Other", settings, active=True)
	active = database.active_profile()
	assert active is not None
	assert active.id == other.id
	assert database.delete_profile(other.id) is True
	assert database.active_profile() is None
	reactivated = database.ensure_active_profile(defaults)
	assert reactivated.id == default.id
	assert reactivated.is_active is True

	assert database.delete_profile(default.id) is True
	recreated = database.ensure_active_profile(defaults)
	assert recreated.name == "Default"
	assert recreated.is_active is True
	assert [profile.name for profile in database.list_profiles()] == ["Default"]
