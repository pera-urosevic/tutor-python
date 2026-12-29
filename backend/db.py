import logging
import random
import sqlite3
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path

from backend.config import Settings
from backend.schemas import StoryPayload, WordGloss
from backend.text import normalize

logger = logging.getLogger(__name__)

BUSY_TIMEOUT_MS = 5000

SCHEMA_VERSION = 4

_SCHEMA = """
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
"""

_PROFILES_SCHEMA = """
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
"""

_AUDIO_SCHEMA = """
CREATE TABLE audio (
	story_id INTEGER NOT NULL,
	sentence_index INTEGER NOT NULL,
	ogg BLOB NOT NULL,
	PRIMARY KEY (story_id, sentence_index)
);
"""

_PROFILE_COLUMNS = (
	"id, name, is_active, target_lang, native_lang, direction, level, lookup_url,"
	" chat_model, ai_url, ai_key, llm_timeout, voice"
)

ProfileRow = tuple[int, str, int, str, str, str, str, str, str, str, str, float, str]


@dataclass(frozen=True)
class Profile:
	id: int
	name: str
	is_active: bool
	target_lang: str
	native_lang: str
	direction: str
	level: str
	lookup_url: str
	chat_model: str
	ai_url: str
	ai_key: str = field(repr=False)
	llm_timeout: float
	voice: str

	def to_settings(self, db_path: str) -> Settings:
		return Settings(
			target_lang=self.target_lang,
			native_lang=self.native_lang,
			direction=self.direction,
			level=self.level,
			lookup_url=self.lookup_url,
			chat_model=self.chat_model,
			ai_url=self.ai_url,
			ai_key=self.ai_key,
			llm_timeout=self.llm_timeout,
			voice=self.voice,
			db_path=db_path,
		)


def _settings_values(settings: Settings) -> tuple[object, ...]:
	"""Return the Settings fields stored per profile, in table order."""
	return (
		settings.target_lang,
		settings.native_lang,
		settings.direction,
		settings.level,
		settings.lookup_url,
		settings.chat_model,
		settings.ai_url,
		settings.ai_key,
		settings.llm_timeout,
		settings.voice,
	)


def _profile_from_row(row: ProfileRow) -> Profile:
	return Profile(
		id=row[0],
		name=row[1],
		is_active=bool(row[2]),
		target_lang=row[3],
		native_lang=row[4],
		direction=row[5],
		level=row[6],
		lookup_url=row[7],
		chat_model=row[8],
		ai_url=row[9],
		ai_key=row[10],
		llm_timeout=row[11],
		voice=row[12],
	)


@dataclass(frozen=True)
class StorySummary:
	id: int
	title: str
	created_at: str


def _language_filter(
	target_lang: str | None, native_lang: str | None
) -> tuple[str, tuple[str, ...]]:
	"""Build a WHERE clause matching the given language pair."""
	conditions: list[str] = []
	params: list[str] = []
	if target_lang is not None:
		conditions.append("target_lang = ?")
		params.append(target_lang)
	if native_lang is not None:
		conditions.append("native_lang = ?")
		params.append(native_lang)
	clause = f" WHERE {' AND '.join(conditions)}" if conditions else ""
	return clause, tuple(params)


class Database:
	def __init__(self, path: Path) -> None:
		self.path = path
		path.parent.mkdir(parents=True, exist_ok=True)
		self.connection = sqlite3.connect(path)
		try:
			self.connection.execute("PRAGMA journal_mode = WAL")
			self.connection.execute(f"PRAGMA busy_timeout = {BUSY_TIMEOUT_MS}")
			row: tuple[int] | None = self.connection.execute("PRAGMA user_version").fetchone()
			version = row[0] if row is not None else 0
			self.migrated_from = version
			if version < 1:
				self.connection.executescript(_SCHEMA)
				version = 1
			if version < 2:
				self.connection.executescript(_PROFILES_SCHEMA)
				version = 2
			if version < 3:
				self.connection.execute(
					"ALTER TABLE profiles ADD COLUMN voice TEXT NOT NULL DEFAULT 'default'"
				)
				version = 3
			if version < 4:
				self.connection.executescript(_AUDIO_SCHEMA)
				version = 4
			if version != self.migrated_from:
				self.connection.execute(f"PRAGMA user_version = {version}")
				self.connection.commit()
		except sqlite3.Error:
			logger.exception("SQLite error while initializing %s", path)
			self.connection.close()
			raise

	def close(self) -> None:
		try:
			self.connection.close()
		except sqlite3.Error:
			logger.exception("SQLite error while closing %s", self.path)

	def save_story(self, story: StoryPayload) -> int:
		cursor = self.connection.execute(
			"INSERT INTO stories (title, target_lang, native_lang, payload_json, created_at)"
			" VALUES (?, ?, ?, ?, ?)",
			(
				story.title,
				story.target_lang,
				story.native_lang,
				story.model_dump_json(),
				datetime.now(UTC).isoformat(),
			),
		)
		self.connection.commit()
		story_id = cursor.lastrowid
		if story_id is None:
			raise sqlite3.DatabaseError("story insert did not return an id")
		return story_id

	def latest_story(
		self, target_lang: str | None = None, native_lang: str | None = None
	) -> StoryPayload | None:
		clause, params = _language_filter(target_lang, native_lang)
		try:
			row: tuple[str] | None = self.connection.execute(
				f"SELECT payload_json FROM stories{clause} ORDER BY id DESC LIMIT 1", params
			).fetchone()
			if row is None:
				return None
			return StoryPayload.model_validate_json(row[0])
		except sqlite3.Error:
			logger.exception("SQLite error while loading the latest story")
			return None
		except ValueError:
			logger.exception("Corrupt story payload in the database")
			return None

	def list_stories(
		self, target_lang: str | None = None, native_lang: str | None = None
	) -> list[StorySummary]:
		clause, params = _language_filter(target_lang, native_lang)
		try:
			rows: list[tuple[int, str, str]] = self.connection.execute(
				f"SELECT id, title, created_at FROM stories{clause} ORDER BY id DESC", params
			).fetchall()
		except sqlite3.Error:
			logger.exception("SQLite error while listing stories")
			return []
		return [StorySummary(id=row[0], title=row[1], created_at=row[2]) for row in rows]

	def get_story(self, story_id: int) -> StoryPayload | None:
		try:
			row: tuple[str] | None = self.connection.execute(
				"SELECT payload_json FROM stories WHERE id = ?", (story_id,)
			).fetchone()
			if row is None:
				return None
			return StoryPayload.model_validate_json(row[0])
		except sqlite3.Error:
			logger.exception("SQLite error while loading story %s", story_id)
			return None
		except ValueError:
			logger.exception("Corrupt story payload for story %s", story_id)
			return None

	def delete_story(self, story_id: int) -> bool:
		try:
			with self.connection:
				self.connection.execute("DELETE FROM audio WHERE story_id = ?", (story_id,))
				cursor = self.connection.execute("DELETE FROM stories WHERE id = ?", (story_id,))
			return cursor.rowcount > 0
		except sqlite3.Error:
			logger.exception("SQLite error while deleting story %s", story_id)
			return False

	def put_audio(self, story_id: int, sentence_index: int, ogg: bytes) -> None:
		self.connection.execute(
			"INSERT OR REPLACE INTO audio (story_id, sentence_index, ogg) VALUES (?, ?, ?)",
			(story_id, sentence_index, ogg),
		)
		self.connection.commit()

	def get_audio(self, story_id: int, sentence_index: int) -> bytes | None:
		try:
			row: tuple[bytes] | None = self.connection.execute(
				"SELECT ogg FROM audio WHERE story_id = ? AND sentence_index = ?",
				(story_id, sentence_index),
			).fetchone()
		except sqlite3.Error:
			logger.exception(
				"SQLite error while loading audio for story %s sentence %s",
				story_id,
				sentence_index,
			)
			return None
		if row is None:
			return None
		return row[0]

	def list_profiles(self) -> list[Profile]:
		try:
			rows: list[ProfileRow] = self.connection.execute(
				f"SELECT {_PROFILE_COLUMNS} FROM profiles ORDER BY id"
			).fetchall()
		except sqlite3.Error:
			logger.exception("SQLite error while listing profiles")
			return []
		return [_profile_from_row(row) for row in rows]

	def get_profile(self, profile_id: int) -> Profile | None:
		try:
			row: ProfileRow | None = self.connection.execute(
				f"SELECT {_PROFILE_COLUMNS} FROM profiles WHERE id = ?", (profile_id,)
			).fetchone()
		except sqlite3.Error:
			logger.exception("SQLite error while loading profile %s", profile_id)
			return None
		if row is None:
			return None
		return _profile_from_row(row)

	def active_profile(self) -> Profile | None:
		try:
			row: ProfileRow | None = self.connection.execute(
				f"SELECT {_PROFILE_COLUMNS} FROM profiles WHERE is_active = 1"
			).fetchone()
		except sqlite3.Error:
			logger.exception("SQLite error while loading the active profile")
			return None
		if row is None:
			return None
		return _profile_from_row(row)

	def create_profile(self, name: str, settings: Settings, *, active: bool = False) -> Profile:
		with self.connection:
			if active:
				self.connection.execute("UPDATE profiles SET is_active = 0 WHERE is_active = 1")
			cursor = self.connection.execute(
				"INSERT INTO profiles (name, is_active, target_lang, native_lang, direction,"
				" level, lookup_url, chat_model, ai_url, ai_key, llm_timeout, voice)"
				" VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
				(name, int(active), *_settings_values(settings)),
			)
		profile_id = cursor.lastrowid
		if profile_id is None:
			raise sqlite3.DatabaseError("profile insert did not return an id")
		profile = self.get_profile(profile_id)
		if profile is None:
			raise sqlite3.DatabaseError(f"profile {profile_id} was not found after insert")
		return profile

	def update_profile(self, profile_id: int, name: str, settings: Settings) -> Profile | None:
		with self.connection:
			cursor = self.connection.execute(
				"UPDATE profiles SET name = ?, target_lang = ?, native_lang = ?, direction = ?,"
				" level = ?, lookup_url = ?, chat_model = ?, ai_url = ?, ai_key = ?,"
				" llm_timeout = ?, voice = ? WHERE id = ?",
				(name, *_settings_values(settings), profile_id),
			)
		if cursor.rowcount == 0:
			return None
		return self.get_profile(profile_id)

	def delete_profile(self, profile_id: int) -> bool:
		try:
			cursor = self.connection.execute("DELETE FROM profiles WHERE id = ?", (profile_id,))
			self.connection.commit()
			return cursor.rowcount > 0
		except sqlite3.Error:
			logger.exception("SQLite error while deleting profile %s", profile_id)
			return False

	def activate_profile(self, profile_id: int) -> Profile | None:
		try:
			with self.connection:
				row: tuple[int] | None = self.connection.execute(
					"SELECT id FROM profiles WHERE id = ?", (profile_id,)
				).fetchone()
				if row is None:
					return None
				self.connection.execute(
					"UPDATE profiles SET is_active = 0 WHERE is_active = 1 AND id != ?",
					(profile_id,),
				)
				self.connection.execute(
					"UPDATE profiles SET is_active = 1 WHERE id = ?", (profile_id,)
				)
		except sqlite3.Error:
			logger.exception("SQLite error while activating profile %s", profile_id)
			return None
		return self.get_profile(profile_id)

	def seed_profile(self, settings: Settings) -> Profile | None:
		"""Import the legacy configuration as Default once, after the first migration."""
		if self.migrated_from >= SCHEMA_VERSION or self.list_profiles():
			return None
		return self.create_profile("Default", settings, active=True)

	def ensure_default_profile(self, defaults: Settings) -> Profile:
		profile = self.active_profile()
		if profile is not None:
			return profile
		profiles = self.list_profiles()
		if profiles:
			return profiles[0]
		return self.create_profile("Default", defaults, active=True)

	def put_gloss(
		self,
		target_lang: str,
		native_lang: str,
		token: str,
		context_hash: str,
		gloss: WordGloss,
	) -> None:
		self.connection.execute(
			"INSERT OR REPLACE INTO glosses"
			" (target_lang, native_lang, token, context_hash, lemma, translation, pos)"
			" VALUES (?, ?, ?, ?, ?, ?, ?)",
			(
				target_lang,
				native_lang,
				token,
				context_hash,
				gloss.lemma,
				gloss.translation,
				gloss.pos,
			),
		)
		self.connection.commit()

	def get_gloss(
		self,
		target_lang: str,
		native_lang: str,
		token: str,
		context_hash: str,
	) -> WordGloss | None:
		try:
			row: tuple[str, str, str] | None = self.connection.execute(
				"SELECT lemma, translation, pos FROM glosses"
				" WHERE target_lang = ? AND native_lang = ? AND token = ? AND context_hash = ?",
				(target_lang, native_lang, token, context_hash),
			).fetchone()
			if row is None:
				return None
			return WordGloss(surface=token, lemma=row[0], translation=row[1], pos=row[2])
		except sqlite3.Error:
			logger.exception("SQLite error while loading gloss %r", token)
			return None
		except ValueError:
			logger.exception("Corrupt gloss payload for %r", token)
			return None

	def random_gloss_tokens(
		self,
		target_lang: str,
		native_lang: str,
		exclude: set[str],
		limit: int,
	) -> list[str]:
		if limit <= 0:
			return []
		try:
			rows: list[tuple[str]] = self.connection.execute(
				"SELECT DISTINCT token FROM glosses WHERE target_lang = ? AND native_lang = ?",
				(target_lang, native_lang),
			).fetchall()
		except sqlite3.Error:
			logger.exception("SQLite error while loading random gloss tokens")
			return []
		candidates: dict[str, str] = {}
		for (token,) in rows:
			normalized = normalize(token)
			if not normalized or normalized in exclude:
				continue
			candidates.setdefault(normalized, token)
		if len(candidates) <= limit:
			return list(candidates.values())
		return random.sample(list(candidates.values()), limit)
