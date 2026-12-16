import logging
import random
import sqlite3
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from backend.schemas import StoryPayload, WordGloss
from backend.text import normalize

logger = logging.getLogger(__name__)

BUSY_TIMEOUT_MS = 5000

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
			if version < 1:
				self.connection.executescript(_SCHEMA)
				self.connection.execute("PRAGMA user_version = 1")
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

	def save_story(self, story: StoryPayload) -> None:
		self.connection.execute(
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
			cursor = self.connection.execute("DELETE FROM stories WHERE id = ?", (story_id,))
			self.connection.commit()
			return cursor.rowcount > 0
		except sqlite3.Error:
			logger.exception("SQLite error while deleting story %s", story_id)
			return False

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
