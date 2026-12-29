import random
from dataclasses import replace
from pathlib import Path
from typing import Annotated, Literal, Self
from urllib.parse import quote, urlsplit

from fastapi import APIRouter, Depends, File, HTTPException, Request, Response, UploadFile
from pydantic import BaseModel, Field, field_validator

from backend.config import Settings, SettingsStore, validate_ai_settings
from backend.db import Database, Profile, StorySummary
from backend.schemas import SentencePayload, StoryPayload, TranslationFeedback, WordGloss
from backend.text import normalize, tokenize
from backend.web.service import (
	GENERATION_RUNNING_TEXT,
	IDLE_TEXT,
	LOOKUP_ERROR_TEXT,
	MAX_NEW_WORDS,
	TRANSLATION_EMPTY_TEXT,
	TRANSLATION_ERROR_TEXT,
	StoryGenerator,
	build_uploaded_story,
	check_story_translation,
	count_new_words,
	find_gloss,
)

StoryState = Literal["idle", "ready", "generating", "error"]

ALLOWED_ORIGIN_HOSTNAMES = frozenset({"127.0.0.1", "localhost"})
UNTRUSTED_ORIGIN_TEXT = "Untrusted request origin"
MAX_REQUEST_BODY_BYTES = 64 * 1024
REQUEST_TOO_LARGE_TEXT = "Request body too large"
MAX_TOPIC_LENGTH = 500
MAX_TRANSLATION_LENGTH = 20_000
WORDS_OPTION_COUNT = 6
WORDS_DISTRACTOR_COUNT = WORDS_OPTION_COUNT - 1
WORDS_NO_STORY_TEXT = "No story is available for a Words round."
WORDS_NOT_ENOUGH_GLOSSES_TEXT = "Not enough glossed words to build a Words round."
PROFILE_NOT_FOUND_TEXT = "Profile not found"
PROFILE_NAME_EXISTS_TEXT = "A profile with that name already exists"


def is_allowed_origin(origin: str) -> bool:
	"""Allow browser origins served from loopback (the app or a Vite dev server)."""
	parsed = urlsplit(origin)
	return parsed.scheme in {"http", "https"} and parsed.hostname in ALLOWED_ORIGIN_HOSTNAMES


def verify_mutation_origin(request: Request) -> None:
	"""Reject browser mutations coming from a foreign origin."""
	if request.method in {"GET", "HEAD", "OPTIONS"}:
		return
	origin = request.headers.get("origin")
	if origin is not None and not is_allowed_origin(origin):
		raise HTTPException(status_code=403, detail=UNTRUSTED_ORIGIN_TEXT)


def verify_request_size(request: Request) -> None:
	"""Reject requests whose declared body exceeds the transport limit."""
	content_length = request.headers.get("content-length", "")
	if content_length.isdigit() and int(content_length) > MAX_REQUEST_BODY_BYTES:
		raise HTTPException(status_code=413, detail=REQUEST_TOO_LARGE_TEXT)


def require_ai_settings(request: Request) -> None:
	"""Reject AI work with a clear 4xx while the active profile has no AI config."""
	settings: Settings = request.app.state.settings_store.settings
	try:
		validate_ai_settings(settings)
	except ValueError as error:
		raise HTTPException(status_code=400, detail=str(error)) from error


def latest_story(settings: Settings) -> StoryPayload | None:
	database = Database(Path(settings.db_path))
	try:
		return database.latest_story(settings.target_lang, settings.native_lang)
	finally:
		database.close()


def story_summaries(settings: Settings) -> list[StorySummary]:
	database = Database(Path(settings.db_path))
	try:
		return database.list_stories(settings.target_lang, settings.native_lang)
	finally:
		database.close()


def selected_story_id(story: StoryPayload | None, stories: list[StorySummary]) -> int | None:
	if story is None or not stories:
		return None
	return stories[0].id


def story_state(generator: StoryGenerator, story: StoryPayload | None) -> StoryState:
	if generator.status == "running":
		return "generating"
	if generator.status == "error":
		return "error"
	if story is not None:
		return "ready"
	return "idle"


# The transport body limit is 64 KiB; 32 KiB of text leaves room for multipart
# overhead, and the per-story word cap still bounds the glossing cost.
MAX_UPLOAD_SIZE_BYTES = 32 * 1024
UPLOAD_READ_CHUNK_BYTES = 1024
UPLOAD_EXTENSION_ERROR_TEXT = "Only .txt files are supported."
UPLOAD_ENCODING_ERROR_TEXT = "The file is not valid UTF-8 text."
UPLOAD_EMPTY_ERROR_TEXT = "The file is empty."
UPLOAD_TOO_LARGE_ERROR_TEXT = "The file is too large."


def read_uploaded_text(upload: UploadFile) -> tuple[str | None, str | None]:
	"""Read an uploaded .txt file in chunks; returns (text, error).

	An oversized file raises HTTP 413 as soon as the cap is exceeded instead of
	being read into memory.
	"""
	filename = upload.filename or ""
	if not filename.lower().endswith(".txt"):
		return None, UPLOAD_EXTENSION_ERROR_TEXT
	data = bytearray()
	while chunk := upload.file.read(UPLOAD_READ_CHUNK_BYTES):
		data.extend(chunk)
		if len(data) > MAX_UPLOAD_SIZE_BYTES:
			raise HTTPException(status_code=413, detail=UPLOAD_TOO_LARGE_ERROR_TEXT)
	try:
		text = data.decode("utf-8-sig")
	except UnicodeDecodeError:
		return None, UPLOAD_ENCODING_ERROR_TEXT
	if not text.strip():
		return None, UPLOAD_EMPTY_ERROR_TEXT
	return text, None


class StorySummaryResponse(BaseModel):
	id: int
	title: str
	created_at: str


class SentenceResponse(BaseModel):
	index: int
	text: str
	tokens: list[str]


class StoryResponse(BaseModel):
	id: int
	title: str
	target_lang: str
	native_lang: str
	sentences: list[SentenceResponse]


class StoryStateResponse(BaseModel):
	state: StoryState
	direction: str
	target_lang: str
	native_lang: str
	selected_story_id: int | None
	stories: list[StorySummaryResponse]
	story: StoryResponse | None
	upload_error: str | None = None


class SelectRequest(BaseModel):
	sentence: int
	token: int
	story_id: int | None = None


class SelectResponse(BaseModel):
	idle_text: str
	gloss: WordGloss | None
	error: str | None
	word_text: str
	sentence_text: str
	lookup_link: str | None
	sentence_lookup_link: str | None
	direction: str
	audio_url: str | None


class TranslationCheckRequest(BaseModel):
	translation: str = Field(default="", max_length=MAX_TRANSLATION_LENGTH)
	story_id: int | None = None


class TranslationCheckResponse(BaseModel):
	feedback: TranslationFeedback | None = None
	error: str | None = None


class RegenerateRequest(BaseModel):
	topic: str | None = Field(default="", max_length=MAX_TOPIC_LENGTH)


class DeleteStoryRequest(BaseModel):
	story_id: int


class WordsRoundResponse(BaseModel):
	story_id: int
	story_title: str
	direction: str
	sentence_tokens: list[str]
	goal_index: int
	options: list[str]
	answer: str
	gloss: WordGloss | None
	lookup_link: str | None


class ProfileResponse(BaseModel):
	id: int
	name: str
	is_active: bool
	target_lang: str
	native_lang: str
	direction: str
	level: str
	lookup_url: str
	chat_model: str
	voice: str
	ai_url: str
	has_key: bool
	llm_timeout: float

	@classmethod
	def from_profile(cls, profile: Profile) -> Self:
		return cls(
			id=profile.id,
			name=profile.name,
			is_active=profile.is_active,
			target_lang=profile.target_lang,
			native_lang=profile.native_lang,
			direction=profile.direction,
			level=profile.level,
			lookup_url=profile.lookup_url,
			chat_model=profile.chat_model,
			voice=profile.voice,
			ai_url=profile.ai_url,
			has_key=bool(profile.ai_key),
			llm_timeout=profile.llm_timeout,
		)


class ProfileRequest(BaseModel):
	name: str = Field(min_length=1)
	target_lang: str | None = None
	native_lang: str | None = None
	direction: str | None = None
	level: str | None = None
	lookup_url: str | None = None
	chat_model: str | None = None
	voice: str | None = None
	ai_url: str | None = None
	ai_key: str = ""
	llm_timeout: float | None = None

	@field_validator("name")
	@classmethod
	def _clean_name(cls, value: str) -> str:
		name = value.strip()
		if not name:
			raise ValueError("name must not be blank")
		return name


def build_story_state(
	settings: Settings,
	generator: StoryGenerator,
	story: StoryPayload | None,
	stories: list[StorySummary],
	selected_story_id: int | None,
	*,
	state: StoryState | None = None,
	upload_error: str | None = None,
) -> StoryStateResponse:
	story_response: StoryResponse | None = None
	if story is not None and selected_story_id is not None:
		story_response = StoryResponse(
			id=selected_story_id,
			title=story.title,
			target_lang=story.target_lang,
			native_lang=story.native_lang,
			sentences=[
				SentenceResponse(index=index, text=sentence.text, tokens=tokenize(sentence.text))
				for index, sentence in enumerate(story.sentences)
			],
		)
	return StoryStateResponse(
		state=state if state is not None else story_state(generator, story),
		direction=settings.direction,
		target_lang=settings.target_lang,
		native_lang=settings.native_lang,
		selected_story_id=selected_story_id,
		stories=[
			StorySummaryResponse(id=summary.id, title=summary.title, created_at=summary.created_at)
			for summary in stories
		],
		story=story_response,
		upload_error=upload_error,
	)


def _story_or_404(settings: Settings, story_id: int | None) -> tuple[int, StoryPayload]:
	database = Database(Path(settings.db_path))
	try:
		if story_id is None:
			stories = database.list_stories(settings.target_lang, settings.native_lang)
			story = database.latest_story(settings.target_lang, settings.native_lang)
			if story is None or not stories:
				raise HTTPException(status_code=404, detail="Story not found")
			return stories[0].id, story
		story = database.get_story(story_id)
		if story is None:
			raise HTTPException(status_code=404, detail="Story not found")
		return story_id, story
	finally:
		database.close()


def merged_profile_settings(request: ProfileRequest, base: Settings, *, keep_key: bool) -> Settings:
	"""Overlay a profile payload on stored settings and run the Settings validation."""
	changes: dict[str, object] = {}
	for name in (
		"target_lang",
		"native_lang",
		"direction",
		"level",
		"lookup_url",
		"chat_model",
		"voice",
		"ai_url",
		"llm_timeout",
	):
		value = getattr(request, name)
		if value is not None:
			changes[name] = value
	if request.ai_key:
		changes["ai_key"] = request.ai_key
	elif not keep_key:
		changes["ai_key"] = ""
	try:
		return replace(base, **changes)
	except ValueError as error:
		raise HTTPException(status_code=422, detail=str(error)) from error


def reseed_default_profile(database: Database, defaults: Settings) -> None:
	"""Keep exactly one active row after the active profile is deleted."""
	for profile in database.list_profiles():
		if profile.name == "Default":
			database.activate_profile(profile.id)
			return
	database.create_profile("Default", defaults, active=True)


def build_words_round(settings: Settings, database: Database) -> WordsRoundResponse:
	playable_stories: list[
		tuple[StorySummary, StoryPayload, list[tuple[SentencePayload, list[str], list[int]]]]
	] = []
	for summary in database.list_stories(settings.target_lang, settings.native_lang):
		story = database.get_story(summary.id)
		if story is None:
			continue
		sentences: list[tuple[SentencePayload, list[str], list[int]]] = []
		for sentence in story.sentences:
			tokens = tokenize(sentence.text)
			word_indices = [index for index, token in enumerate(tokens) if normalize(token)]
			if word_indices:
				sentences.append((sentence, tokens, word_indices))
		if sentences:
			playable_stories.append((summary, story, sentences))
	if not playable_stories:
		raise HTTPException(status_code=404, detail=WORDS_NO_STORY_TEXT)
	summary, story, sentences = random.choice(playable_stories)
	sentence, tokens, word_indices = random.choice(sentences)
	goal_index = random.choice(word_indices)
	answer = tokens[goal_index]
	distractors = database.random_gloss_tokens(
		settings.target_lang,
		settings.native_lang,
		{normalize(answer)},
		WORDS_DISTRACTOR_COUNT,
	)
	if len(distractors) < WORDS_DISTRACTOR_COUNT:
		raise HTTPException(status_code=409, detail=WORDS_NOT_ENOUGH_GLOSSES_TEXT)
	options = [answer, *distractors]
	random.shuffle(options)
	gloss = find_gloss(sentence, answer)
	lookup_link = (
		settings.lookup_url.replace("{word}", quote(answer)) if settings.lookup_url else None
	)
	return WordsRoundResponse(
		story_id=summary.id,
		story_title=story.title,
		direction=settings.direction,
		sentence_tokens=tokens,
		goal_index=goal_index,
		options=options,
		answer=answer,
		gloss=gloss,
		lookup_link=lookup_link,
	)


def create_api_router(settings: Settings, generator: StoryGenerator) -> APIRouter:
	router = APIRouter(
		prefix="/api",
		dependencies=[Depends(verify_mutation_origin), Depends(verify_request_size)],
	)

	def current_settings(request: Request) -> Settings:
		"""Read the shared holder so profile mutations apply without a restart."""
		store: SettingsStore | None = getattr(request.app.state, "settings_store", None)
		return store.settings if store is not None else settings

	@router.get("/story", response_model=StoryStateResponse)
	def get_story(
		settings: Annotated[Settings, Depends(current_settings)],
		story_id: int | None = None,
	) -> StoryStateResponse:
		stories: list[StorySummary]
		if story_id is None:
			story = latest_story(settings)
			stories = story_summaries(settings)
			resolved_story_id = selected_story_id(story, stories)
		else:
			database = Database(Path(settings.db_path))
			try:
				story = database.get_story(story_id)
				stories = database.list_stories()
			finally:
				database.close()
			if story is None:
				raise HTTPException(status_code=404, detail="Story not found")
			resolved_story_id = story_id
		return build_story_state(settings, generator, story, stories, resolved_story_id)

	@router.post("/select", response_model=SelectResponse)
	def select_word(
		request: SelectRequest,
		settings: Annotated[Settings, Depends(current_settings)],
	) -> SelectResponse:
		story_id, story = _story_or_404(settings, request.story_id)
		if not 0 <= request.sentence < len(story.sentences):
			raise HTTPException(status_code=404, detail="Sentence not found")
		selected_sentence = story.sentences[request.sentence]
		tokens = tokenize(selected_sentence.text)
		if not 0 <= request.token < len(tokens):
			raise HTTPException(status_code=404, detail="Word not found")
		surface = tokens[request.token]
		lookup_link = (
			settings.lookup_url.replace("{word}", quote(surface)) if settings.lookup_url else None
		)
		sentence_lookup_link = (
			settings.lookup_url.replace("{word}", quote(selected_sentence.text))
			if settings.lookup_url
			else None
		)
		gloss = find_gloss(selected_sentence, surface)
		error = LOOKUP_ERROR_TEXT if gloss is None else None
		database = Database(Path(settings.db_path))
		try:
			has_audio = database.get_audio(story_id, request.sentence) is not None
		finally:
			database.close()
		audio_url = (
			f"/api/audio?story_id={story_id}&sentence={request.sentence}" if has_audio else None
		)
		return SelectResponse(
			idle_text=IDLE_TEXT,
			gloss=gloss,
			error=error,
			word_text=surface,
			sentence_text=selected_sentence.text,
			lookup_link=lookup_link,
			sentence_lookup_link=sentence_lookup_link,
			direction=settings.direction,
			audio_url=audio_url,
		)

	@router.post(
		"/translation/check",
		response_model=TranslationCheckResponse,
		dependencies=[Depends(require_ai_settings)],
	)
	def check_translation(
		request: TranslationCheckRequest,
		settings: Annotated[Settings, Depends(current_settings)],
	) -> TranslationCheckResponse:
		_, story = _story_or_404(settings, request.story_id)
		text = request.translation.strip()
		if not text:
			return TranslationCheckResponse(error=TRANSLATION_EMPTY_TEXT)
		feedback = check_story_translation(settings, story, text)
		if feedback is None:
			return TranslationCheckResponse(error=TRANSLATION_ERROR_TEXT)
		return TranslationCheckResponse(feedback=feedback)

	@router.post(
		"/story/regenerate",
		response_model=StoryStateResponse,
		dependencies=[Depends(require_ai_settings)],
	)
	def regenerate_story(
		settings: Annotated[Settings, Depends(current_settings)],
		request: RegenerateRequest | None = None,
	) -> StoryStateResponse:
		topic = ""
		if request is not None and request.topic is not None:
			topic = request.topic.strip()
		stories = story_summaries(settings)
		if not generator.start(topic or None):
			raise HTTPException(status_code=409, detail=GENERATION_RUNNING_TEXT)
		return build_story_state(settings, generator, None, stories, None, state="generating")

	@router.post(
		"/story/upload",
		response_model=StoryStateResponse,
		dependencies=[Depends(require_ai_settings)],
	)
	def upload_story(
		settings: Annotated[Settings, Depends(current_settings)],
		story_file: Annotated[UploadFile, File()],
	) -> StoryStateResponse:
		story = latest_story(settings)
		stories = story_summaries(settings)
		text, upload_error = read_uploaded_text(story_file)
		if text is None:
			state: StoryState = "ready" if story is not None else story_state(generator, story)
			return build_story_state(
				settings,
				generator,
				story,
				stories,
				selected_story_id(story, stories),
				state=state,
				upload_error=upload_error,
			)
		payload = build_uploaded_story(settings, story_file.filename or "", text)
		new_words = count_new_words(payload)
		if new_words > MAX_NEW_WORDS:
			raise HTTPException(
				status_code=413,
				detail=f"Story has {new_words} new words; the limit is {MAX_NEW_WORDS}.",
			)
		if not generator.start_glossing(payload):
			raise HTTPException(status_code=409, detail=GENERATION_RUNNING_TEXT)
		return build_story_state(settings, generator, None, stories, None, state="generating")

	@router.post("/story/delete", response_model=StoryStateResponse)
	def delete_story(
		request: DeleteStoryRequest,
		settings: Annotated[Settings, Depends(current_settings)],
	) -> StoryStateResponse:
		database = Database(Path(settings.db_path))
		try:
			database.delete_story(request.story_id)
			story = database.latest_story(settings.target_lang, settings.native_lang)
			stories = database.list_stories(settings.target_lang, settings.native_lang)
		finally:
			database.close()
		if story is None and generator.status != "error":
			generator.start()
		return build_story_state(
			settings, generator, story, stories, selected_story_id(story, stories)
		)

	@router.get("/audio")
	def get_audio(story_id: int, sentence: int) -> Response:
		database = Database(Path(settings.db_path))
		try:
			story = database.get_story(story_id)
			if story is None:
				raise HTTPException(status_code=404, detail="Story not found")
			if not 0 <= sentence < len(story.sentences):
				raise HTTPException(status_code=404, detail="Sentence not found")
			ogg = database.get_audio(story_id, sentence)
			if ogg is None:
				raise HTTPException(status_code=404, detail="Audio not found")
		finally:
			database.close()
		return Response(
			content=ogg,
			media_type="audio/ogg",
			headers={"Cache-Control": "public, max-age=31536000, immutable"},
		)

	@router.get("/words/round", response_model=WordsRoundResponse)
	def get_words_round(
		settings: Annotated[Settings, Depends(current_settings)],
	) -> WordsRoundResponse:
		database = Database(Path(settings.db_path))
		try:
			return build_words_round(settings, database)
		finally:
			database.close()

	@router.get("/profiles", response_model=list[ProfileResponse])
	def list_profiles() -> list[ProfileResponse]:
		database = Database(Path(settings.db_path))
		try:
			return [ProfileResponse.from_profile(profile) for profile in database.list_profiles()]
		finally:
			database.close()

	@router.post("/profiles", response_model=ProfileResponse, status_code=201)
	def create_profile(request: Request, profile: ProfileRequest) -> ProfileResponse:
		store: SettingsStore = request.app.state.settings_store
		profile_settings = merged_profile_settings(profile, store.settings, keep_key=False)
		database = Database(Path(store.settings.db_path))
		try:
			if any(existing.name == profile.name for existing in database.list_profiles()):
				raise HTTPException(status_code=409, detail=PROFILE_NAME_EXISTS_TEXT)
			created = database.create_profile(profile.name, profile_settings)
			if database.active_profile() is None:
				created = database.activate_profile(created.id) or created
		finally:
			database.close()
		store.refresh()
		return ProfileResponse.from_profile(created)

	@router.put("/profiles/{profile_id}", response_model=ProfileResponse)
	def update_profile(
		profile_id: int, request: Request, profile: ProfileRequest
	) -> ProfileResponse:
		store: SettingsStore = request.app.state.settings_store
		database = Database(Path(store.settings.db_path))
		try:
			existing = database.get_profile(profile_id)
			if existing is None:
				raise HTTPException(status_code=404, detail=PROFILE_NOT_FOUND_TEXT)
			if any(
				other.id != profile_id and other.name == profile.name
				for other in database.list_profiles()
			):
				raise HTTPException(status_code=409, detail=PROFILE_NAME_EXISTS_TEXT)
			updated = database.update_profile(
				profile_id,
				profile.name,
				merged_profile_settings(
					profile, existing.to_settings(store.settings.db_path), keep_key=True
				),
			)
		finally:
			database.close()
		if updated is None:
			raise HTTPException(status_code=404, detail=PROFILE_NOT_FOUND_TEXT)
		store.refresh()
		return ProfileResponse.from_profile(updated)

	@router.delete("/profiles/{profile_id}", response_model=list[ProfileResponse])
	def delete_profile(profile_id: int, request: Request) -> list[ProfileResponse]:
		store: SettingsStore = request.app.state.settings_store
		db_path = store.settings.db_path
		database = Database(Path(db_path))
		try:
			if database.get_profile(profile_id) is None:
				raise HTTPException(status_code=404, detail=PROFILE_NOT_FOUND_TEXT)
			database.delete_profile(profile_id)
			if database.active_profile() is None:
				reseed_default_profile(database, Settings(db_path=db_path))
			profiles = database.list_profiles()
		finally:
			database.close()
		store.refresh()
		return [ProfileResponse.from_profile(profile) for profile in profiles]

	@router.post("/profiles/{profile_id}/activate", response_model=ProfileResponse)
	def activate_profile(profile_id: int, request: Request) -> ProfileResponse:
		store: SettingsStore = request.app.state.settings_store
		database = Database(Path(store.settings.db_path))
		try:
			activated = database.activate_profile(profile_id)
		finally:
			database.close()
		if activated is None:
			raise HTTPException(status_code=404, detail=PROFILE_NOT_FOUND_TEXT)
		store.refresh()
		return ProfileResponse.from_profile(activated)

	return router
