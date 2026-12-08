import hashlib
import logging
import re
import threading
from pathlib import Path
from typing import Literal

from app import chains
from app.config import Settings
from app.db import Database
from app.schemas import SentencePayload, StoryPayload, WordGloss
from app.text import normalize, tokenize

logger = logging.getLogger(__name__)

IDLE_TEXT = "Select a word"
LOOKUP_ERROR_TEXT = "Could not look up this word."
UPLOAD_ERROR_TEXT = "Could not read that file."
DEFAULT_UPLOAD_TITLE = "Uploaded story"

_SENTENCE_BOUNDARY = re.compile(r"(?<=[.!?])\s+")

GenerationStatus = Literal["idle", "running", "ready", "error"]


class StoryGenerator:
	def __init__(self, settings: Settings) -> None:
		self.settings = settings
		self._lock = threading.Lock()
		self._status: GenerationStatus = "idle"
		self._thread: threading.Thread | None = None
		self._topic: str | None = None

	@property
	def status(self) -> GenerationStatus:
		with self._lock:
			return self._status

	def start(self, topic: str | None = None) -> None:
		with self._lock:
			if self._status == "running":
				return
			self._topic = topic
			self._status = "running"
			self._thread = threading.Thread(target=self._generate, daemon=True)
			self._thread.start()

	def _generate(self) -> None:
		try:
			story = chains.generate_story(self.settings, self._topic)
			database = Database(Path(self.settings.db_path))
			try:
				database.save_story(story)
			finally:
				database.close()
		except Exception:
			logger.exception("Story generation failed")
			self._finish("error")
		else:
			self._finish("ready")

	def start_glossing(self, story: StoryPayload) -> None:
		with self._lock:
			if self._status == "running":
				return
			self._status = "running"
			self._thread = threading.Thread(target=self._gloss, args=(story,), daemon=True)
			self._thread.start()

	def _gloss(self, story: StoryPayload) -> None:
		try:
			glossed = gloss_story(self.settings, story)
			database = Database(Path(self.settings.db_path))
			try:
				database.save_story(glossed)
			finally:
				database.close()
		except Exception:
			logger.exception("Story glossing failed")
			self._finish("error")
		else:
			self._finish("ready")

	def _finish(self, status: GenerationStatus) -> None:
		with self._lock:
			self._status = status


def find_gloss(sentence: SentencePayload, token: str) -> WordGloss | None:
	surface = normalize(token)
	for gloss in sentence.glosses:
		if gloss.normalized_surface == surface:
			return gloss
	return None


def context_hash(sentence: str) -> str:
	return hashlib.sha256(sentence.encode()).hexdigest()


def split_sentences(text: str) -> list[str]:
	"""Split text after ., ! or ? followed by whitespace, dropping empty parts."""
	return [part.strip() for part in _SENTENCE_BOUNDARY.split(text) if part.strip()]


def build_uploaded_story(settings: Settings, filename: str, text: str) -> StoryPayload:
	"""Build a story payload from an uploaded text file; glosses are filled by gloss_story."""
	title = Path(filename).stem.strip() or DEFAULT_UPLOAD_TITLE
	return StoryPayload(
		title=title,
		target_lang=settings.target_lang,
		native_lang=settings.native_lang,
		sentences=[
			SentencePayload(text=sentence, glosses=[]) for sentence in split_sentences(text)
		],
	)


def lookup_missing_gloss(settings: Settings, sentence: str, token: str) -> WordGloss | None:
	database = Database(Path(settings.db_path))
	try:
		cached = database.get_gloss(
			settings.target_lang,
			settings.native_lang,
			token,
			context_hash(sentence),
		)
		if cached is not None:
			return cached
		gloss = chains.lookup_gloss(settings, database, sentence, token)
		if gloss is not None:
			database.put_gloss(
				settings.target_lang,
				settings.native_lang,
				token,
				context_hash(sentence),
				gloss,
			)
		return gloss
	finally:
		database.close()


def gloss_story(settings: Settings, story: StoryPayload) -> StoryPayload:
	"""Gloss every word of every sentence so reading needs no lazy lookup."""
	processed: list[SentencePayload] = []
	for sentence in story.sentences:
		glosses = list(sentence.glosses)
		known = {gloss.normalized_surface for gloss in glosses}
		for token in tokenize(sentence.text):
			surface = normalize(token)
			if not surface or surface in known:
				continue
			gloss = lookup_missing_gloss(settings, sentence.text, token)
			if gloss is None:
				continue
			glosses.append(gloss)
			known.add(gloss.normalized_surface)
		processed.append(SentencePayload(text=sentence.text, glosses=glosses))
	return StoryPayload(
		title=story.title,
		target_lang=story.target_lang,
		native_lang=story.native_lang,
		sentences=processed,
	)
