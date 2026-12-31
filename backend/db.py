import random
import sqlite3
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Self, cast

from backend.config import Direction, Level, Settings
from backend.crypto import KeyCipher
from backend.schemas import StoryDraft, WordGloss
from backend.text import normalize

BUSY_TIMEOUT_MS = 5000
SCHEMA_VERSION = 1

_SCHEMA = """
CREATE TABLE stories (
	id INTEGER PRIMARY KEY,
	title TEXT NOT NULL,
	target_lang TEXT NOT NULL,
	native_lang TEXT NOT NULL,
	created_at TEXT NOT NULL
);

CREATE INDEX stories_language_pair
	ON stories (target_lang, native_lang, id DESC);

CREATE TABLE sentences (
	id INTEGER PRIMARY KEY,
	story_id INTEGER NOT NULL REFERENCES stories(id) ON DELETE CASCADE,
	position INTEGER NOT NULL,
	text TEXT NOT NULL,
	UNIQUE (story_id, position)
);

CREATE TABLE words (
	id INTEGER PRIMARY KEY,
	sentence_id INTEGER NOT NULL REFERENCES sentences(id) ON DELETE CASCADE,
	position INTEGER NOT NULL,
	surface TEXT NOT NULL,
	normalized TEXT NOT NULL,
	lemma TEXT,
	translation TEXT,
	pos TEXT,
	pronunciation TEXT,
	UNIQUE (sentence_id, position)
);

CREATE TABLE glosses (
	target_lang TEXT NOT NULL,
	native_lang TEXT NOT NULL,
	token TEXT NOT NULL,
	context_hash TEXT NOT NULL,
	lemma TEXT NOT NULL,
	translation TEXT NOT NULL,
	pos TEXT NOT NULL,
	pronunciation TEXT,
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
	llm_timeout REAL NOT NULL,
	voice TEXT NOT NULL
);

CREATE UNIQUE INDEX profiles_single_active ON profiles (is_active)
	WHERE is_active = 1;

CREATE TABLE audio (
	sentence_id INTEGER PRIMARY KEY REFERENCES sentences(id) ON DELETE CASCADE,
	ogg BLOB NOT NULL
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
	direction: Direction
	level: Level
	lookup_url: str
	chat_model: str
	ai_url: str
	ai_key: str = field(repr=False)
	llm_timeout: float
	voice: str

	@property
	def has_key(self) -> bool:
		return bool(self.ai_key)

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


@dataclass(frozen=True)
class StorySummary:
	id: int
	title: str
	created_at: str


@dataclass(frozen=True)
class WordRow:
	id: int
	position: int
	surface: str
	normalized: str
	gloss: WordGloss | None


@dataclass(frozen=True)
class SentenceRow:
	id: int
	position: int
	text: str
	words: list[WordRow]


@dataclass(frozen=True)
class StoryRecord:
	id: int
	title: str
	target_lang: str
	native_lang: str
	created_at: str
	sentences: list[SentenceRow]


@dataclass(frozen=True)
class SavedStory:
	id: int
	sentence_ids: list[int]


def _settings_values(settings: Settings) -> tuple[object, ...]:
	"""Return Settings fields stored per profile, in table order (excluding ai_key)."""
	return (
		settings.target_lang,
		settings.native_lang,
		settings.direction,
		settings.level,
		settings.lookup_url,
		settings.chat_model,
		settings.ai_url,
		settings.llm_timeout,
		settings.voice,
	)


class Database:
	"""One context-managed SQLite connection; commits on success, rolls back on error."""

	def __init__(self, path: Path) -> None:
		self.path = path
		self._connection: sqlite3.Connection | None = None
		self._cipher: KeyCipher | None = None

	def __enter__(self) -> Self:
		self.path.parent.mkdir(parents=True, exist_ok=True)
		connection = sqlite3.connect(self.path)
		try:
			connection.execute("PRAGMA journal_mode = WAL")
			connection.execute(f"PRAGMA busy_timeout = {BUSY_TIMEOUT_MS}")
			connection.execute("PRAGMA foreign_keys = ON")
			self._connection = connection
			self._cipher = KeyCipher.for_database(self.path)
			self._migrate(connection)
		except Exception:
			self._connection = None
			self._cipher = None
			connection.close()
			raise
		return self

	def __exit__(self, exc_type: object, exc: object, tb: object) -> None:
		connection = self._connection
		self._connection = None
		self._cipher = None
		if connection is None:
			return
		try:
			if exc_type is None:
				connection.commit()
			else:
				connection.rollback()
		finally:
			connection.close()

	@property
	def connection(self) -> sqlite3.Connection:
		if self._connection is None:
			raise RuntimeError("Database must be used as a context manager")
		return self._connection

	@property
	def cipher(self) -> KeyCipher:
		if self._cipher is None:
			raise RuntimeError("Database must be used as a context manager")
		return self._cipher

	def _migrate(self, connection: sqlite3.Connection) -> None:
		row: tuple[int] | None = connection.execute("PRAGMA user_version").fetchone()
		version = row[0] if row is not None else 0
		if version > SCHEMA_VERSION:
			raise RuntimeError(f"Unsupported database schema version {version}")
		if version < 1:
			connection.executescript(_SCHEMA)
			connection.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")

	def _profile_from_row(self, row: ProfileRow) -> Profile:
		return Profile(
			id=row[0],
			name=row[1],
			is_active=bool(row[2]),
			target_lang=row[3],
			native_lang=row[4],
			direction=cast(Direction, row[5]),
			level=cast(Level, row[6]),
			lookup_url=row[7],
			chat_model=row[8],
			ai_url=row[9],
			ai_key=self.cipher.decrypt(row[10]),
			llm_timeout=row[11],
			voice=row[12],
		)

	# Stories

	def save_story(self, draft: StoryDraft) -> SavedStory:
		connection = self.connection
		cursor = connection.execute(
			"INSERT INTO stories (title, target_lang, native_lang, created_at) VALUES (?, ?, ?, ?)",
			(
				draft.title,
				draft.target_lang,
				draft.native_lang,
				datetime.now(UTC).isoformat(),
			),
		)
		story_id = cursor.lastrowid
		if story_id is None:
			raise sqlite3.DatabaseError("story insert did not return an id")
		sentence_ids: list[int] = []
		for sentence_position, sentence in enumerate(draft.sentences):
			sentence_cursor = connection.execute(
				"INSERT INTO sentences (story_id, position, text) VALUES (?, ?, ?)",
				(story_id, sentence_position, sentence.text),
			)
			sentence_id = sentence_cursor.lastrowid
			if sentence_id is None:
				raise sqlite3.DatabaseError("sentence insert did not return an id")
			sentence_ids.append(sentence_id)
			for word_position, word in enumerate(sentence.words):
				gloss = word.gloss
				connection.execute(
					"INSERT INTO words (sentence_id, position, surface, normalized,"
					" lemma, translation, pos, pronunciation)"
					" VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
					(
						sentence_id,
						word_position,
						word.surface,
						word.normalized,
						gloss.lemma if gloss is not None else None,
						gloss.translation if gloss is not None else None,
						gloss.pos if gloss is not None else None,
						gloss.pronunciation if gloss is not None else None,
					),
				)
		return SavedStory(id=story_id, sentence_ids=sentence_ids)

	def list_stories(self, target_lang: str, native_lang: str) -> list[StorySummary]:
		rows: list[tuple[int, str, str]] = self.connection.execute(
			"SELECT id, title, created_at FROM stories"
			" WHERE target_lang = ? AND native_lang = ? ORDER BY id DESC",
			(target_lang, native_lang),
		).fetchall()
		return [StorySummary(id=row[0], title=row[1], created_at=row[2]) for row in rows]

	def latest_story(self, target_lang: str, native_lang: str) -> StoryRecord | None:
		row: tuple[int] | None = self.connection.execute(
			"SELECT id FROM stories WHERE target_lang = ? AND native_lang = ? ORDER BY id DESC LIMIT 1",
			(target_lang, native_lang),
		).fetchone()
		if row is None:
			return None
		return self.get_story(row[0], target_lang=target_lang, native_lang=native_lang)

	def get_story(
		self,
		story_id: int,
		*,
		target_lang: str | None = None,
		native_lang: str | None = None,
	) -> StoryRecord | None:
		conditions = ["id = ?"]
		params: list[object] = [story_id]
		if target_lang is not None:
			conditions.append("target_lang = ?")
			params.append(target_lang)
		if native_lang is not None:
			conditions.append("native_lang = ?")
			params.append(native_lang)
		row: tuple[int, str, str, str, str] | None = self.connection.execute(
			"SELECT id, title, target_lang, native_lang, created_at FROM stories"
			f" WHERE {' AND '.join(conditions)}",
			params,
		).fetchone()
		if row is None:
			return None
		sentences: list[SentenceRow] = []
		sentence_rows: list[tuple[int, int, str]] = self.connection.execute(
			"SELECT id, position, text FROM sentences WHERE story_id = ? ORDER BY position",
			(story_id,),
		).fetchall()
		for sentence_id, position, text in sentence_rows:
			words: list[WordRow] = []
			word_rows: list[
				tuple[int, int, str, str, str | None, str | None, str | None, str | None]
			] = self.connection.execute(
				"SELECT id, position, surface, normalized, lemma, translation, pos, pronunciation"
				" FROM words WHERE sentence_id = ? ORDER BY position",
				(sentence_id,),
			).fetchall()
			for (
				word_id,
				word_position,
				surface,
				normalized,
				lemma,
				translation,
				pos,
				pronunciation,
			) in word_rows:
				gloss = None
				if translation is not None or lemma is not None or pos is not None:
					gloss = WordGloss(
						surface=surface,
						lemma=lemma or "",
						translation=translation or "",
						pos=pos or "",
						pronunciation=pronunciation,
					)
				words.append(
					WordRow(
						id=word_id,
						position=word_position,
						surface=surface,
						normalized=normalized,
						gloss=gloss,
					)
				)
			sentences.append(
				SentenceRow(
					id=sentence_id,
					position=position,
					text=text,
					words=words,
				)
			)
		return StoryRecord(
			id=row[0],
			title=row[1],
			target_lang=row[2],
			native_lang=row[3],
			created_at=row[4],
			sentences=sentences,
		)

	def delete_story(self, story_id: int) -> bool:
		cursor = self.connection.execute("DELETE FROM stories WHERE id = ?", (story_id,))
		return cursor.rowcount > 0

	# Audio

	def put_audio(self, sentence_id: int, ogg: bytes) -> None:
		self.connection.execute(
			"INSERT OR REPLACE INTO audio (sentence_id, ogg) VALUES (?, ?)",
			(sentence_id, ogg),
		)

	def get_audio(self, sentence_id: int) -> bytes | None:
		row: tuple[bytes] | None = self.connection.execute(
			"SELECT ogg FROM audio WHERE sentence_id = ?",
			(sentence_id,),
		).fetchone()
		if row is None:
			return None
		return row[0]

	def has_audio(self, sentence_id: int) -> bool:
		row = self.connection.execute(
			"SELECT 1 FROM audio WHERE sentence_id = ?",
			(sentence_id,),
		).fetchone()
		return row is not None

	# Profiles

	def list_profiles(self) -> list[Profile]:
		rows: list[ProfileRow] = self.connection.execute(
			f"SELECT {_PROFILE_COLUMNS} FROM profiles ORDER BY id"
		).fetchall()
		return [self._profile_from_row(row) for row in rows]

	def get_profile(self, profile_id: int) -> Profile | None:
		row: ProfileRow | None = self.connection.execute(
			f"SELECT {_PROFILE_COLUMNS} FROM profiles WHERE id = ?",
			(profile_id,),
		).fetchone()
		if row is None:
			return None
		return self._profile_from_row(row)

	def active_profile(self) -> Profile | None:
		row: ProfileRow | None = self.connection.execute(
			f"SELECT {_PROFILE_COLUMNS} FROM profiles WHERE is_active = 1"
		).fetchone()
		if row is None:
			return None
		return self._profile_from_row(row)

	def create_profile(self, name: str, settings: Settings, *, active: bool = False) -> Profile:
		connection = self.connection
		if active:
			connection.execute("UPDATE profiles SET is_active = 0 WHERE is_active = 1")
		encrypted_key = self.cipher.encrypt(settings.ai_key)
		cursor = connection.execute(
			"INSERT INTO profiles (name, is_active, target_lang, native_lang, direction,"
			" level, lookup_url, chat_model, ai_url, ai_key, llm_timeout, voice)"
			" VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
			(name, int(active), *_insert_profile_values(settings, encrypted_key)),
		)
		profile_id = cursor.lastrowid
		if profile_id is None:
			raise sqlite3.DatabaseError("profile insert did not return an id")
		profile = self.get_profile(profile_id)
		if profile is None:
			raise sqlite3.DatabaseError(f"profile {profile_id} was not found after insert")
		return profile

	def update_profile(self, profile_id: int, name: str, settings: Settings) -> Profile | None:
		existing = self.get_profile(profile_id)
		if existing is None:
			return None
		key = settings.ai_key or existing.ai_key
		encrypted_key = self.cipher.encrypt(key)
		cursor = self.connection.execute(
			"UPDATE profiles SET name = ?, target_lang = ?, native_lang = ?, direction = ?,"
			" level = ?, lookup_url = ?, chat_model = ?, ai_url = ?, ai_key = ?,"
			" llm_timeout = ?, voice = ? WHERE id = ?",
			(
				name,
				settings.target_lang,
				settings.native_lang,
				settings.direction,
				settings.level,
				settings.lookup_url,
				settings.chat_model,
				settings.ai_url,
				encrypted_key,
				settings.llm_timeout,
				settings.voice,
				profile_id,
			),
		)
		if cursor.rowcount == 0:
			return None
		return self.get_profile(profile_id)

	def delete_profile(self, profile_id: int) -> bool:
		cursor = self.connection.execute(
			"DELETE FROM profiles WHERE id = ?",
			(profile_id,),
		)
		return cursor.rowcount > 0

	def activate_profile(self, profile_id: int) -> Profile | None:
		connection = self.connection
		row: tuple[int] | None = connection.execute(
			"SELECT id FROM profiles WHERE id = ?",
			(profile_id,),
		).fetchone()
		if row is None:
			return None
		connection.execute(
			"UPDATE profiles SET is_active = 0 WHERE is_active = 1 AND id != ?",
			(profile_id,),
		)
		connection.execute(
			"UPDATE profiles SET is_active = 1 WHERE id = ?",
			(profile_id,),
		)
		return self.get_profile(profile_id)

	def ensure_active_profile(self, defaults: Settings) -> Profile:
		active = self.active_profile()
		if active is not None:
			return active
		profiles = self.list_profiles()
		for profile in profiles:
			if profile.name == "Default":
				activated = self.activate_profile(profile.id)
				if activated is None:
					raise sqlite3.DatabaseError("failed to activate Default profile")
				return activated
		return self.create_profile("Default", defaults, active=True)

	# Gloss cache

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
			" (target_lang, native_lang, token, context_hash, lemma, translation, pos,"
			" pronunciation)"
			" VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
			(
				target_lang,
				native_lang,
				token,
				context_hash,
				gloss.lemma,
				gloss.translation,
				gloss.pos,
				gloss.pronunciation,
			),
		)

	def get_gloss(
		self,
		target_lang: str,
		native_lang: str,
		token: str,
		context_hash: str,
	) -> WordGloss | None:
		row: tuple[str, str, str, str | None] | None = self.connection.execute(
			"SELECT lemma, translation, pos, pronunciation FROM glosses"
			" WHERE target_lang = ? AND native_lang = ? AND token = ? AND context_hash = ?",
			(target_lang, native_lang, token, context_hash),
		).fetchone()
		if row is None:
			return None
		return WordGloss(
			surface=token,
			lemma=row[0],
			translation=row[1],
			pos=row[2],
			pronunciation=row[3],
		)

	def random_gloss_tokens(
		self,
		target_lang: str,
		native_lang: str,
		exclude: set[str],
		limit: int,
	) -> list[str]:
		if limit <= 0:
			return []
		rows: list[tuple[str]] = self.connection.execute(
			"SELECT DISTINCT token FROM glosses WHERE target_lang = ? AND native_lang = ?",
			(target_lang, native_lang),
		).fetchall()
		candidates: dict[str, str] = {}
		for (token,) in rows:
			normalized = normalize(token)
			if not normalized or normalized in exclude:
				continue
			candidates.setdefault(normalized, token)
		if len(candidates) <= limit:
			return list(candidates.values())
		return random.sample(list(candidates.values()), limit)


def _insert_profile_values(settings: Settings, encrypted_key: str) -> tuple[object, ...]:
	target_lang, native_lang, direction, level, lookup_url, chat_model, ai_url, timeout, voice = (
		_settings_values(settings)
	)
	return (
		target_lang,
		native_lang,
		direction,
		level,
		lookup_url,
		chat_model,
		ai_url,
		encrypted_key,
		timeout,
		voice,
	)
