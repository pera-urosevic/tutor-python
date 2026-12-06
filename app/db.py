import sqlite3
from datetime import UTC, datetime
from pathlib import Path

from app.schemas import StoryPayload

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

CREATE TABLE audio (
	cache_key TEXT PRIMARY KEY,
	path TEXT NOT NULL,
	text TEXT NOT NULL,
	voice TEXT NOT NULL,
	engine TEXT NOT NULL,
	created_at TEXT NOT NULL
);
"""


class Database:
	def __init__(self, path: Path) -> None:
		self.path = path
		self.connection = sqlite3.connect(path)
		row: tuple[int] | None = self.connection.execute("PRAGMA user_version").fetchone()
		version = row[0] if row is not None else 0
		if version < 1:
			self.connection.executescript(_SCHEMA)
			self.connection.execute("PRAGMA user_version = 1")
			self.connection.commit()

	def close(self) -> None:
		self.connection.close()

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

	def latest_story(self) -> StoryPayload | None:
		row: tuple[str] | None = self.connection.execute(
			"SELECT payload_json FROM stories ORDER BY id DESC LIMIT 1"
		).fetchone()
		if row is None:
			return None
		return StoryPayload.model_validate_json(row[0])
