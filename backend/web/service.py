import logging
import threading
from pathlib import Path
from typing import Literal

from backend import audio, chains
from backend.config import Settings, SettingsStore
from backend.db import Database
from backend.schemas import SentencePayload, StoryPayload, TranslationFeedback, WordGloss
from backend.text import normalize, split_sentences, tokenize

logger = logging.getLogger(__name__)

IDLE_TEXT = "Select a word"
LOOKUP_ERROR_TEXT = "Could not look up this word."
UPLOAD_ERROR_TEXT = "Could not read that file."
TRANSLATION_EMPTY_TEXT = "Type a translation first."
TRANSLATION_ERROR_TEXT = "Could not check this translation."
GENERATION_RUNNING_TEXT = "A story generation is already running."
DEFAULT_UPLOAD_TITLE = "Uploaded story"
MAX_NEW_WORDS = 100

GenerationStatus = Literal["idle", "running", "ready", "error"]


class StoryGenerator:
	def __init__(self, settings: Settings, settings_store: SettingsStore | None = None) -> None:
		self.settings = settings
		self._settings_store = settings_store
		self._lock = threading.Lock()
		self._status: GenerationStatus = "idle"
		self._thread: threading.Thread | None = None
		self._topic: str | None = None

	def _current_settings(self) -> Settings:
		"""Read the active profile settings once at the start of a run."""
		if self._settings_store is None:
			return self.settings
		return self._settings_store.settings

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
		settings = self._current_settings()
		try:
			story = chains.generate_story(settings, self._topic)
			glossed = gloss_story(settings, story)
			database = Database(Path(settings.db_path))
			try:
				story_id = database.save_story(glossed)
				_synthesize_story_audio(settings, database, story_id, glossed)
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
		settings = self._current_settings()
		try:
			glossed = gloss_story(settings, story)
			database = Database(Path(settings.db_path))
			try:
				story_id = database.save_story(glossed)
				_synthesize_story_audio(settings, database, story_id, glossed)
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


def _synthesize_story_audio(
	settings: Settings, database: Database, story_id: int, story: StoryPayload
) -> None:
	"""Synthesize and store one audio row per sentence, skipping failures."""
	for index, sentence in enumerate(story.sentences):
		try:
			ogg = audio.synthesize_sentence(sentence.text, settings.target_lang, settings.voice)
		except Exception:
			logger.exception(
				"Sentence audio synthesis failed for story %s sentence %s", story_id, index
			)
			continue
		if ogg is None:
			logger.error(
				"Sentence audio synthesis failed for story %s sentence %s", story_id, index
			)
			continue
		database.put_audio(story_id, index, ogg)


def _gloss_index(glosses: list[WordGloss]) -> dict[str, WordGloss]:
	"""Index glosses by normalized surface, keeping the first gloss for a surface."""
	index: dict[str, WordGloss] = {}
	for gloss in glosses:
		index.setdefault(gloss.normalized_surface, gloss)
	return index


def _merge_window(glosses: list[WordGloss], surface: str) -> list[WordGloss] | None:
	"""Order one contiguous window so its surfaces concatenate to surface."""
	if not surface:
		return [] if not glosses else None
	for index, gloss in enumerate(glosses):
		part = gloss.normalized_surface
		if part and surface.startswith(part):
			rest = _merge_window(glosses[:index] + glosses[index + 1 :], surface[len(part) :])
			if rest is not None:
				return [gloss, *rest]
	return None


def _merged_gloss(glosses: list[WordGloss], surface: str, token: str) -> WordGloss | None:
	"""Merge the shortest contiguous window that tiles surface, in token order."""
	for size in range(2, len(glosses) + 1):
		for start in range(len(glosses) - size + 1):
			ordered = _merge_window(glosses[start : start + size], surface)
			if ordered is not None:
				stem = ordered[-1]
				return WordGloss(
					surface=token,
					lemma=stem.lemma,
					translation=" ".join(part.translation for part in ordered),
					pos=stem.pos,
					pronunciation=stem.pronunciation,
				)
	return None


def _resolve_gloss(
	glosses: list[WordGloss], index: dict[str, WordGloss], token: str
) -> WordGloss | None:
	surface = normalize(token)
	if not surface:
		return None
	exact = index.get(surface)
	if exact is not None:
		return exact
	return _merged_gloss(glosses, surface, token)


def resolve_gloss(sentence: SentencePayload, token: str) -> WordGloss | None:
	return _resolve_gloss(sentence.glosses, _gloss_index(sentence.glosses), token)


def find_gloss(sentence: SentencePayload, token: str) -> WordGloss | None:
	return resolve_gloss(sentence, token)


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
		index = _gloss_index(sentence.glosses)
		for token in tokenize(sentence.text):
			surface = normalize(token)
			if surface and _resolve_gloss(sentence.glosses, index, token) is None:
				new_words.add(surface)
	return len(new_words)


def _cache_gloss(
	settings: Settings, database: Database, sentence: str, token: str, gloss: WordGloss
) -> None:
	"""Store a gloss in the cache unless this word/context pair is already cached."""
	context_hash = chains.gloss_cache_key(settings, sentence)
	if database.get_gloss(settings.target_lang, settings.native_lang, token, context_hash) is None:
		database.put_gloss(settings.target_lang, settings.native_lang, token, context_hash, gloss)


def gloss_story(settings: Settings, story: StoryPayload) -> StoryPayload:
	"""Gloss every word of every sentence so reading needs no lazy lookup."""
	processed: list[SentencePayload] = []
	cached: dict[str, WordGloss] = {}
	database = Database(Path(settings.db_path))
	try:
		for sentence in story.sentences:
			glosses = list(sentence.glosses)
			index = _gloss_index(glosses)
			for token in tokenize(sentence.text):
				surface = normalize(token)
				if not surface:
					continue
				gloss = _resolve_gloss(glosses, index, token)
				if gloss is None:
					gloss = cached.get(surface)
					if gloss is None:
						gloss = lookup_missing_gloss(settings, database, sentence.text, token)
						if gloss is None:
							continue
						cached[surface] = gloss
					added = WordGloss(
						surface=token,
						lemma=gloss.lemma,
						translation=gloss.translation,
						pos=gloss.pos,
						pronunciation=gloss.pronunciation,
					)
					glosses.append(added)
					index.setdefault(surface, added)
					gloss = added
				_cache_gloss(settings, database, sentence.text, token, gloss)
			processed.append(SentencePayload(text=sentence.text, glosses=glosses))
	finally:
		database.close()
	return StoryPayload(
		title=story.title,
		target_lang=story.target_lang,
		native_lang=story.native_lang,
		sentences=processed,
	)
