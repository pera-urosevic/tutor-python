import logging
import re
import threading
from pathlib import Path
from typing import Literal

from backend import chains
from backend.config import Settings
from backend.db import Database
from backend.schemas import SentencePayload, StoryPayload, TranslationFeedback, WordGloss
from backend.text import normalize, tokenize

logger = logging.getLogger(__name__)

IDLE_TEXT = "Select a word"
LOOKUP_ERROR_TEXT = "Could not look up this word."
UPLOAD_ERROR_TEXT = "Could not read that file."
TRANSLATION_EMPTY_TEXT = "Type a translation first."
TRANSLATION_ERROR_TEXT = "Could not check this translation."
GENERATION_RUNNING_TEXT = "A story generation is already running."
DEFAULT_UPLOAD_TITLE = "Uploaded story"
MAX_NEW_WORDS = 100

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

	def start(self, topic: str | None = None) -> bool:
		"""Start generating a story; return False when a generation is already running."""
		with self._lock:
			if self._status == "running":
				return False
			self._topic = topic
			self._status = "running"
			self._thread = threading.Thread(target=self._generate, daemon=True)
			self._thread.start()
			return True

	def _generate(self) -> None:
		try:
			story = chains.generate_story(self.settings, self._topic)
			glossed = gloss_story(self.settings, story)
			database = Database(Path(self.settings.db_path))
			try:
				database.save_story(glossed)
			finally:
				database.close()
		except Exception:
			logger.exception("Story generation failed")
			self._finish("error")
		else:
			self._finish("ready")

	def start_glossing(self, story: StoryPayload) -> bool:
		"""Start glossing a story; return False when a generation is already running."""
		with self._lock:
			if self._status == "running":
				return False
			self._status = "running"
			self._thread = threading.Thread(target=self._gloss, args=(story,), daemon=True)
			self._thread.start()
			return True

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


def resolve_gloss(sentence: SentencePayload, token: str) -> WordGloss | None:
	surface = normalize(token)
	for gloss in sentence.glosses:
		if gloss.normalized_surface == surface:
			return gloss
	merged: list[WordGloss] = []
	for gloss in sentence.glosses:
		merged.append(gloss)
		joined = "".join(part.normalized_surface for part in merged)
		if joined == surface:
			stem = merged[-1]
			return WordGloss(
				surface=token,
				lemma=stem.lemma,
				translation=" ".join(part.translation for part in merged),
				pos=stem.pos,
				pronunciation=stem.pronunciation,
			)
		if not surface.startswith(joined):
			merged.clear()
	return None


def find_gloss(sentence: SentencePayload, token: str) -> WordGloss | None:
	return resolve_gloss(sentence, token)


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


def check_story_translation(
	settings: Settings,
	story: StoryPayload,
	translation: str,
) -> TranslationFeedback | None:
	return chains.check_translation(settings, story, translation)


def lookup_missing_gloss(
	settings: Settings, database: Database, sentence: str, token: str
) -> WordGloss | None:
	return chains.lookup_gloss(settings, database, sentence, token)


def count_new_words(story: StoryPayload) -> int:
	"""Count distinct normalized tokens that the payload has no gloss for."""
	new_words: set[str] = set()
	for sentence in story.sentences:
		for token in tokenize(sentence.text):
			surface = normalize(token)
			if surface and resolve_gloss(sentence, token) is None:
				new_words.add(surface)
	return len(new_words)


def gloss_story(settings: Settings, story: StoryPayload) -> StoryPayload:
	"""Gloss every word of every sentence so reading needs no lazy lookup."""
	processed: list[SentencePayload] = []
	cached: dict[str, WordGloss] = {}
	database = Database(Path(settings.db_path))
	try:
		for sentence in story.sentences:
			glosses = list(sentence.glosses)
			for token in tokenize(sentence.text):
				surface = normalize(token)
				current = SentencePayload(text=sentence.text, glosses=glosses)
				if not surface or resolve_gloss(current, token) is not None:
					continue
				gloss = cached.get(surface)
				if gloss is None:
					gloss = lookup_missing_gloss(settings, database, sentence.text, token)
					if gloss is None:
						continue
					cached[surface] = gloss
				glosses.append(
					WordGloss(
						surface=token,
						lemma=gloss.lemma,
						translation=gloss.translation,
						pos=gloss.pos,
						pronunciation=gloss.pronunciation,
					)
				)
			processed.append(SentencePayload(text=sentence.text, glosses=glosses))
	finally:
		database.close()
	return StoryPayload(
		title=story.title,
		target_lang=story.target_lang,
		native_lang=story.native_lang,
		sentences=processed,
	)
