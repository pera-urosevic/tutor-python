import logging
import threading
from collections.abc import Callable
from pathlib import Path
from typing import BinaryIO, Literal

from backend import audio, chains
from backend.config import Settings, SettingsStore
from backend.db import Database, StoryRecord
from backend.schemas import (
	SentenceDraft,
	SentencePayload,
	StoryDraft,
	StoryPayload,
	TranslationFeedback,
	WordDraft,
	WordGloss,
)
from backend.text import normalize, split_sentences, tokenize

logger = logging.getLogger(__name__)

DEFAULT_UPLOAD_TITLE = "Uploaded story"
MAX_NEW_WORDS = 100
MAX_UPLOAD_SIZE_BYTES = 32 * 1024
UPLOAD_READ_CHUNK_BYTES = 1024

GenerationStatus = Literal["idle", "running", "ready", "error"]


class UploadError(Exception):
	def __init__(self, status_code: int, detail: str) -> None:
		super().__init__(detail)
		self.status_code = status_code
		self.detail = detail


class StoryGenerator:
	"""Single background story generation/glossing job with in-memory status."""

	def __init__(self, settings_store: SettingsStore) -> None:
		self._settings_store = settings_store
		self._lock = threading.Lock()
		self._status: GenerationStatus = "idle"
		self._thread: threading.Thread | None = None

	@property
	def status(self) -> GenerationStatus:
		with self._lock:
			return self._status

	def start(self, topic: str | None = None) -> bool:
		"""Start generating a story; return False when a job is already running."""
		settings = self._settings_store.settings
		return self._start_job(settings, lambda captured: self._generate(captured, topic))

	def start_glossing(self, story: StoryPayload) -> bool:
		"""Start glossing an uploaded story; return False when a job is already running."""
		settings = self._settings_store.settings
		return self._start_job(
			settings,
			lambda captured: self._gloss_and_save(captured, story),
		)

	def _start_job(
		self,
		settings: Settings,
		target: Callable[[Settings], None],
	) -> bool:
		with self._lock:
			if self._status == "running":
				return False
			self._status = "running"

			def runner() -> None:
				try:
					target(settings)
				except Exception:
					logger.exception("Story job failed")
					self._finish("error")
				else:
					self._finish("ready")

			self._thread = threading.Thread(target=runner, daemon=True)
			self._thread.start()
			return True

	def _finish(self, status: GenerationStatus) -> None:
		with self._lock:
			self._status = status

	def _generate(self, settings: Settings, topic: str | None) -> None:
		story = chains.generate_story(settings, topic)
		story = story.model_copy(
			update={
				"target_lang": settings.target_lang,
				"native_lang": settings.native_lang,
			}
		)
		self._gloss_and_save(settings, story)

	def _gloss_and_save(self, settings: Settings, story: StoryPayload) -> None:
		draft = gloss_story(settings, story)
		with Database(Path(settings.db_path)) as database:
			saved = database.save_story(draft)
		for sentence, sentence_id in zip(draft.sentences, saved.sentence_ids, strict=True):
			try:
				ogg = audio.synthesize_sentence(sentence.text, settings.target_lang, settings.voice)
			except Exception:
				logger.exception(
					"Sentence audio synthesis failed for story %s sentence %s",
					saved.id,
					sentence_id,
				)
				continue
			if ogg is None:
				logger.error(
					"Sentence audio synthesis failed for story %s sentence %s",
					saved.id,
					sentence_id,
				)
				continue
			with Database(Path(settings.db_path)) as database:
				database.put_audio(sentence_id, ogg)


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
	glosses: list[WordGloss],
	index: dict[str, WordGloss],
	token: str,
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


def read_uploaded_text(filename: str, stream: BinaryIO) -> str:
	"""Read and validate an uploaded .txt file, raising UploadError on bad input."""
	if not filename.lower().endswith(".txt"):
		raise UploadError(400, "Only .txt files are supported.")
	data = bytearray()
	while chunk := stream.read(UPLOAD_READ_CHUNK_BYTES):
		data.extend(chunk)
		if len(data) > MAX_UPLOAD_SIZE_BYTES:
			raise UploadError(413, "The file is too large.")
	try:
		text = data.decode("utf-8-sig")
	except UnicodeDecodeError as error:
		raise UploadError(400, "The file is not valid UTF-8 text.") from error
	if not text.strip():
		raise UploadError(400, "The file is empty.")
	return text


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


def check_story_translation(
	settings: Settings,
	story: StoryRecord,
	translation: str,
) -> TranslationFeedback | None:
	story_text = " ".join(sentence.text for sentence in story.sentences)
	return chains.check_translation(settings, story_text, translation)


def _cache_gloss(
	settings: Settings,
	sentence: str,
	token: str,
	gloss: WordGloss,
) -> None:
	"""Store a gloss in the cache unless this word/context pair is already cached."""
	context_hash = chains.gloss_cache_key(settings, sentence)
	with Database(Path(settings.db_path)) as database:
		if (
			database.get_gloss(settings.target_lang, settings.native_lang, token, context_hash)
			is None
		):
			database.put_gloss(
				settings.target_lang,
				settings.native_lang,
				token,
				context_hash,
				gloss,
			)


def gloss_story(settings: Settings, story: StoryPayload) -> StoryDraft:
	"""Gloss every token of every sentence so reading needs no lazy lookup."""
	in_run_cache: dict[tuple[str, str], WordGloss] = {}
	sentences: list[SentenceDraft] = []
	for sentence in story.sentences:
		context_hash = chains.gloss_cache_key(settings, sentence.text)
		glosses = list(sentence.glosses)
		index = _gloss_index(glosses)
		words: list[WordDraft] = []
		for token in tokenize(sentence.text):
			surface = normalize(token)
			if not surface:
				words.append(WordDraft(surface=token, normalized=surface, gloss=None))
				continue
			gloss = _resolve_gloss(glosses, index, token)
			if gloss is None:
				cache_key = (context_hash, surface)
				gloss = in_run_cache.get(cache_key)
				if gloss is None:
					with Database(Path(settings.db_path)) as database:
						gloss = chains.lookup_gloss(settings, database, sentence.text, token)
					if gloss is None:
						words.append(WordDraft(surface=token, normalized=surface, gloss=None))
						continue
					in_run_cache[cache_key] = gloss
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
			_cache_gloss(settings, sentence.text, token, gloss)
			words.append(WordDraft(surface=token, normalized=surface, gloss=gloss))
		sentences.append(SentenceDraft(text=sentence.text, words=words))
	return StoryDraft(
		title=story.title,
		target_lang=story.target_lang,
		native_lang=story.native_lang,
		sentences=sentences,
	)
