import hashlib
import logging
import threading
import time
from collections import OrderedDict
from collections.abc import Callable
from dataclasses import dataclass

import langcodes
from langchain.chat_models import init_chat_model
from langchain_core.language_models import BaseChatModel
from langchain_core.prompts import ChatPromptTemplate
from pydantic import BaseModel

from backend.config import Settings
from backend.db import Database
from backend.schemas import (
	StoryPayload,
	TranslationFeedback,
	WordGloss,
)

logger = logging.getLogger(__name__)

LLM_MAX_RETRIES = 0
REQUEST_DEADLINE_FACTOR = 2.0
RETRY_BACKOFF_SECONDS = 1.0
MAX_ATTEMPTS = 2
_RETRYABLE_STATUS_CODES = frozenset({408, 409, 425, 429, 500, 502, 503, 504})
_MODEL_CACHE_LIMIT = 8


@dataclass(frozen=True)
class _ModelEntry:
	fingerprint: str
	model: BaseChatModel


_model_lock = threading.Lock()
_model_cache: OrderedDict[tuple[str, str, float], _ModelEntry] = OrderedDict()


def _should_retry(error: Exception) -> bool:
	status_code: object = getattr(error, "status_code", None)
	return not isinstance(status_code, int) or status_code in _RETRYABLE_STATUS_CODES


STORY_PROMPT = ChatPromptTemplate.from_messages(
	[
		(
			"system",
			(
				"You write short stories for language learners. Write the story in {target_lang}. "
				"Aim for a {level} level. "
				"Gloss every word in {native_lang}. Return a title in {target_lang}, the "
				"target_lang and native_lang language codes, and the story as a list of sentences. "
				"For each sentence provide the text and one WordGloss per word: the surface form as "
				"it appears, the lemma, the {native_lang} translation, the part of speech, and an "
				"optional pronunciation."
			),
		),
		("human", "Write a short story about {topic}."),
	]
)

GLOSS_SYSTEM_PROMPT = (
	"You gloss one word for a language learner. The sentence is in {target_lang} "
	"and the gloss must be in {native_lang}. Use the full sentence as context to "
	"disambiguate the word. Return the surface form as it appears, the lemma, the "
	"translation, the part of speech, and an optional pronunciation."
)
GLOSS_HUMAN_PROMPT = "Sentence: {sentence}\nWord: {token}"

GLOSS_PROMPT = ChatPromptTemplate.from_messages(
	[
		("system", GLOSS_SYSTEM_PROMPT),
		("human", GLOSS_HUMAN_PROMPT),
	]
)

TRANSLATION_PROMPT = ChatPromptTemplate.from_messages(
	[
		(
			"system",
			(
				"You review a language learner's translation. The story is in {target_lang} "
				"and the learner translated it into {native_lang}. Compare the translation "
				"with the story. Return a short verdict in {native_lang} and a list of "
				"corrections: the learner's original text, the corrected text, and an "
				"explanation of at most one sentence in {native_lang}. Return an empty "
				"correction list when the translation is already good."
			),
		),
		("human", "Story:\n{story}\n\nLearner translation:\n{translation}"),
	]
)

GLOSS_PROMPT_HASH = hashlib.sha256(
	f"{GLOSS_SYSTEM_PROMPT}\n{GLOSS_HUMAN_PROMPT}".encode()
).hexdigest()[:16]


def language_name(code: str) -> str:
	try:
		return langcodes.Language.get(code).display_name()
	except ValueError:
		return code


def build_chat_model(settings: Settings) -> BaseChatModel:
	"""Return a chat model cached by non-secret config and key fingerprint."""
	fingerprint = hashlib.sha256(settings.ai_key.encode()).hexdigest()
	cache_key = (settings.chat_model, settings.ai_url, settings.llm_timeout)
	with _model_lock:
		entry = _model_cache.get(cache_key)
		if entry is not None and entry.fingerprint == fingerprint:
			_model_cache.move_to_end(cache_key)
			return entry.model
		model: BaseChatModel = init_chat_model(
			settings.chat_model,
			model_provider="openai",
			base_url=settings.ai_url,
			api_key=settings.ai_key,
			timeout=settings.llm_timeout,
			max_retries=LLM_MAX_RETRIES,
		)
		_model_cache[cache_key] = _ModelEntry(fingerprint=fingerprint, model=model)
		while len(_model_cache) > _MODEL_CACHE_LIMIT:
			_model_cache.popitem(last=False)
		return model


def _run_with_retry[T: BaseModel](
	settings: Settings,
	call: Callable[[], T],
	description: str,
) -> T | None:
	started = time.monotonic()
	deadline = settings.llm_timeout * REQUEST_DEADLINE_FACTOR
	for attempt in range(MAX_ATTEMPTS):
		try:
			return call()
		except Exception as error:
			logger.exception("%s failed", description)
			if not _should_retry(error):
				break
		remaining = deadline - (time.monotonic() - started)
		if attempt == MAX_ATTEMPTS - 1 or remaining <= 0:
			break
		time.sleep(min(RETRY_BACKOFF_SECONDS, remaining))
	return None


def _structured_call[T: BaseModel](
	settings: Settings,
	prompt: ChatPromptTemplate,
	schema: type[T],
	inputs: dict[str, object],
	description: str,
) -> T | None:
	def call() -> T:
		chain = prompt | build_chat_model(settings).with_structured_output(schema)
		result = chain.invoke(inputs)
		return schema.model_validate(result)

	return _run_with_retry(settings, call, description)


def generate_story(settings: Settings, topic: str | None = None) -> StoryPayload:
	result = _structured_call(
		settings,
		STORY_PROMPT,
		StoryPayload,
		{
			"target_lang": language_name(settings.target_lang),
			"native_lang": language_name(settings.native_lang),
			"level": settings.level,
			"topic": topic or "an everyday situation",
		},
		"Story generation",
	)
	if result is None:
		raise RuntimeError("Story generation failed")
	return result


def check_translation(
	settings: Settings,
	story_text: str,
	translation: str,
) -> TranslationFeedback | None:
	return _structured_call(
		settings,
		TRANSLATION_PROMPT,
		TranslationFeedback,
		{
			"target_lang": language_name(settings.target_lang),
			"native_lang": language_name(settings.native_lang),
			"story": story_text,
			"translation": translation,
		},
		"Translation check",
	)


def gloss_cache_key(settings: Settings, sentence: str) -> str:
	"""Version the cache by model and prompt so stale glosses are never served."""
	version = f"{settings.chat_model}:{GLOSS_PROMPT_HASH}"
	return hashlib.sha256(f"{version}\n{sentence}".encode()).hexdigest()


def lookup_gloss(
	settings: Settings,
	db: Database,
	sentence: str,
	token: str,
) -> WordGloss | None:
	context_hash = gloss_cache_key(settings, sentence)
	cached = db.get_gloss(settings.target_lang, settings.native_lang, token, context_hash)
	if cached is not None:
		return cached
	gloss = _structured_call(
		settings,
		GLOSS_PROMPT,
		WordGloss,
		{
			"target_lang": language_name(settings.target_lang),
			"native_lang": language_name(settings.native_lang),
			"sentence": sentence,
			"token": token,
		},
		f"Gloss lookup for {token!r}",
	)
	if gloss is None:
		return None
	db.put_gloss(settings.target_lang, settings.native_lang, token, context_hash, gloss)
	return gloss
