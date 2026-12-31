import random
import sqlite3
from pathlib import Path
from typing import Annotated
from urllib.parse import quote, urlsplit

from fastapi import APIRouter, Depends, File, HTTPException, Request, Response, UploadFile

from backend.config import Settings, SettingsStore, validate_ai_settings
from backend.db import Database, Profile, StoryRecord, StorySummary, WordRow
from backend.schemas import (
	DeleteStoryRequest,
	ProfileRequest,
	ProfileResponse,
	RegenerateRequest,
	SelectRequest,
	SelectResponse,
	SentenceResponse,
	StoryResponse,
	StoryState,
	StoryStateResponse,
	StorySummaryResponse,
	TranslationCheckRequest,
	TranslationCheckResponse,
	WordsRoundResponse,
)
from backend.text import normalize
from backend.web.service import (
	MAX_NEW_WORDS,
	StoryGenerator,
	UploadError,
	build_uploaded_story,
	check_story_translation,
	count_new_words,
	read_uploaded_text,
)

ALLOWED_ORIGIN_HOSTNAMES = frozenset({"127.0.0.1", "localhost"})
UNTRUSTED_ORIGIN_TEXT = "Untrusted request origin"
MAX_REQUEST_BODY_BYTES = 64 * 1024
REQUEST_TOO_LARGE_TEXT = "Request body too large"
GENERATION_RUNNING_TEXT = "A story generation is already running."
WORDS_OPTION_COUNT = 6
WORDS_DISTRACTOR_COUNT = WORDS_OPTION_COUNT - 1
WORDS_NO_STORY_TEXT = "No story is available for a Words round."
WORDS_NOT_ENOUGH_GLOSSES_TEXT = "Not enough glossed words to build a Words round."
PROFILE_NOT_FOUND_TEXT = "Profile not found"
PROFILE_NAME_EXISTS_TEXT = "A profile with that name already exists"
STORY_NOT_FOUND_TEXT = "Story not found"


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


def _store(request: Request) -> SettingsStore:
	store: object = request.app.state.settings_store
	if not isinstance(store, SettingsStore):
		raise TypeError("settings store is not configured")
	return store


def _generator(request: Request) -> StoryGenerator:
	generator: object = request.app.state.generator
	if not isinstance(generator, StoryGenerator):
		raise TypeError("story generator is not configured")
	return generator


def current_settings(request: Request) -> Settings:
	return _store(request).settings


def require_ai_settings(
	settings: Annotated[Settings, Depends(current_settings)],
) -> None:
	try:
		validate_ai_settings(settings)
	except ValueError as error:
		raise HTTPException(status_code=400, detail=str(error)) from error


def _lookup_link(template: str, text: str) -> str | None:
	if not template:
		return None
	return template.replace("{word}", quote(text, safe=""))


def _story_to_response(story: StoryRecord) -> StoryResponse:
	return StoryResponse(
		id=story.id,
		title=story.title,
		target_lang=story.target_lang,
		native_lang=story.native_lang,
		sentences=[
			SentenceResponse(
				index=sentence.position,
				text=sentence.text,
				tokens=[word.surface for word in sentence.words],
			)
			for sentence in story.sentences
		],
	)


def _state_for(generator: StoryGenerator, story: StoryRecord | None) -> StoryState:
	status = generator.status
	if status == "running":
		return "generating"
	if status == "error":
		return "error"
	if story is not None:
		return "ready"
	return "idle"


def build_story_state(
	settings: Settings,
	generator: StoryGenerator,
	story: StoryRecord | None,
	stories: list[StorySummary],
	selected_story_id: int | None,
	*,
	state: StoryState | None = None,
) -> StoryStateResponse:
	story_response: StoryResponse | None = None
	if story is not None and selected_story_id is not None:
		story_response = _story_to_response(story)
	return StoryStateResponse(
		state=state if state is not None else _state_for(generator, story),
		direction=settings.direction,
		target_lang=settings.target_lang,
		native_lang=settings.native_lang,
		selected_story_id=selected_story_id,
		stories=[
			StorySummaryResponse(id=summary.id, title=summary.title, created_at=summary.created_at)
			for summary in stories
		],
		story=story_response,
	)


def _profile_response(profile: Profile) -> ProfileResponse:
	return ProfileResponse(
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
		has_key=profile.has_key,
		llm_timeout=profile.llm_timeout,
	)


def _profile_settings(
	profile: ProfileRequest,
	db_path: str,
	*,
	existing_key: str | None = None,
) -> Settings:
	payload = profile.model_dump(exclude={"name"})
	if existing_key is not None and not payload["ai_key"]:
		payload["ai_key"] = existing_key
	payload["db_path"] = db_path
	return Settings.model_validate(payload)


def build_words_round(
	settings: Settings,
	database: Database,
) -> WordsRoundResponse:
	playable: list[tuple[StorySummary, list[tuple[str, list[WordRow]]]]] = []
	for summary in database.list_stories(settings.target_lang, settings.native_lang):
		story = database.get_story(summary.id)
		if story is None:
			continue
		sentences = [
			(sentence.text, sentence.words)
			for sentence in story.sentences
			if any(word.gloss is not None for word in sentence.words)
		]
		if sentences:
			playable.append((summary, sentences))
	if not playable:
		raise HTTPException(status_code=404, detail=WORDS_NO_STORY_TEXT)
	summary, sentences = random.choice(playable)
	_, words = random.choice(sentences)
	glossed_words = [word for word in words if word.gloss is not None]
	goal = random.choice(glossed_words)
	answer = goal.surface
	if goal.gloss is None:
		raise RuntimeError("glossed word is missing its gloss")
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
	return WordsRoundResponse(
		story_id=summary.id,
		story_title=summary.title,
		direction=settings.direction,
		sentence_tokens=[word.surface for word in words],
		goal_index=words.index(goal),
		options=options,
		answer=answer,
		gloss=goal.gloss,
		lookup_link=_lookup_link(settings.lookup_url, answer),
	)


def create_api_router() -> APIRouter:
	router = APIRouter(
		prefix="/api",
		dependencies=[Depends(verify_mutation_origin), Depends(verify_request_size)],
	)

	@router.get("/story", response_model=StoryStateResponse)
	def get_story(
		request: Request,
		settings: Annotated[Settings, Depends(current_settings)],
		story_id: int | None = None,
	) -> StoryStateResponse:
		generator = _generator(request)
		with Database(Path(settings.db_path)) as database:
			stories = database.list_stories(settings.target_lang, settings.native_lang)
			if story_id is None:
				story = database.latest_story(settings.target_lang, settings.native_lang)
				selected = story.id if story is not None else None
			else:
				story = database.get_story(
					story_id,
					target_lang=settings.target_lang,
					native_lang=settings.native_lang,
				)
				if story is None:
					raise HTTPException(status_code=404, detail=STORY_NOT_FOUND_TEXT)
				selected = story_id
		return build_story_state(settings, generator, story, stories, selected)

	@router.post("/select", response_model=SelectResponse)
	def select_word(
		body: SelectRequest,
		settings: Annotated[Settings, Depends(current_settings)],
	) -> SelectResponse:
		with Database(Path(settings.db_path)) as database:
			if body.story_id is None:
				story = database.latest_story(settings.target_lang, settings.native_lang)
			else:
				story = database.get_story(
					body.story_id,
					target_lang=settings.target_lang,
					native_lang=settings.native_lang,
				)
			if story is None:
				raise HTTPException(status_code=404, detail=STORY_NOT_FOUND_TEXT)
			if not 0 <= body.sentence < len(story.sentences):
				raise HTTPException(status_code=404, detail="Sentence not found")
			sentence = story.sentences[body.sentence]
			if not 0 <= body.token < len(sentence.words):
				raise HTTPException(status_code=404, detail="Word not found")
			word = sentence.words[body.token]
			has_audio = database.has_audio(sentence.id)
		return SelectResponse(
			gloss=word.gloss,
			word_text=word.surface,
			sentence_text=sentence.text,
			lookup_link=_lookup_link(settings.lookup_url, word.surface),
			sentence_lookup_link=_lookup_link(settings.lookup_url, sentence.text),
			direction=settings.direction,
			audio_url=f"/api/audio/{sentence.id}" if has_audio else None,
		)

	@router.post(
		"/story/regenerate",
		response_model=StoryStateResponse,
		dependencies=[Depends(require_ai_settings)],
	)
	def regenerate_story(
		request: Request,
		settings: Annotated[Settings, Depends(current_settings)],
		body: RegenerateRequest | None = None,
	) -> StoryStateResponse:
		generator = _generator(request)
		topic = ""
		if body is not None and body.topic is not None:
			topic = body.topic.strip()
		with Database(Path(settings.db_path)) as database:
			stories = database.list_stories(settings.target_lang, settings.native_lang)
		if not generator.start(topic or None):
			raise HTTPException(status_code=409, detail=GENERATION_RUNNING_TEXT)
		return build_story_state(
			settings,
			generator,
			None,
			stories,
			None,
			state="generating",
		)

	@router.post(
		"/story/upload",
		response_model=StoryStateResponse,
		dependencies=[Depends(require_ai_settings)],
	)
	def upload_story(
		request: Request,
		settings: Annotated[Settings, Depends(current_settings)],
		story_file: Annotated[UploadFile, File()],
	) -> StoryStateResponse:
		generator = _generator(request)
		try:
			text = read_uploaded_text(story_file.filename or "", story_file.file)
		except UploadError as error:
			raise HTTPException(status_code=error.status_code, detail=error.detail) from error
		payload = build_uploaded_story(settings, story_file.filename or "", text)
		new_words = count_new_words(payload)
		if new_words > MAX_NEW_WORDS:
			raise HTTPException(
				status_code=413,
				detail=f"Story has {new_words} new words; the limit is {MAX_NEW_WORDS}.",
			)
		with Database(Path(settings.db_path)) as database:
			stories = database.list_stories(settings.target_lang, settings.native_lang)
		if not generator.start_glossing(payload):
			raise HTTPException(status_code=409, detail=GENERATION_RUNNING_TEXT)
		return build_story_state(
			settings,
			generator,
			None,
			stories,
			None,
			state="generating",
		)

	@router.post("/story/delete", response_model=StoryStateResponse)
	def delete_story(
		request: Request,
		body: DeleteStoryRequest,
		settings: Annotated[Settings, Depends(current_settings)],
	) -> StoryStateResponse:
		generator = _generator(request)
		with Database(Path(settings.db_path)) as database:
			database.delete_story(body.story_id)
			story = database.latest_story(settings.target_lang, settings.native_lang)
			stories = database.list_stories(settings.target_lang, settings.native_lang)
		if generator.status == "running":
			state: StoryState = "generating"
		elif story is not None:
			state = _state_for(generator, story)
		else:
			state = "idle"
		selected = story.id if story is not None else None
		return build_story_state(settings, generator, story, stories, selected, state=state)

	@router.get("/audio/{sentence_id}")
	def get_audio(
		sentence_id: int,
		settings: Annotated[Settings, Depends(current_settings)],
	) -> Response:
		with Database(Path(settings.db_path)) as database:
			ogg = database.get_audio(sentence_id)
		if ogg is None:
			raise HTTPException(status_code=404, detail="Audio not found")
		return Response(
			content=ogg,
			media_type="audio/ogg",
			headers={"Cache-Control": "public, max-age=31536000, immutable"},
		)

	@router.post(
		"/translation/check",
		response_model=TranslationCheckResponse,
		dependencies=[Depends(require_ai_settings)],
	)
	def check_translation(
		body: TranslationCheckRequest,
		settings: Annotated[Settings, Depends(current_settings)],
	) -> TranslationCheckResponse:
		text = body.translation.strip()
		if not text:
			raise HTTPException(status_code=422, detail="Translation must not be empty.")
		with Database(Path(settings.db_path)) as database:
			if body.story_id is None:
				story = database.latest_story(settings.target_lang, settings.native_lang)
			else:
				story = database.get_story(
					body.story_id,
					target_lang=settings.target_lang,
					native_lang=settings.native_lang,
				)
		if story is None:
			raise HTTPException(status_code=404, detail=STORY_NOT_FOUND_TEXT)
		feedback = check_story_translation(settings, story, text)
		if feedback is None:
			raise HTTPException(status_code=502, detail="Translation check failed.")
		return TranslationCheckResponse(feedback=feedback)

	@router.get("/words/round", response_model=WordsRoundResponse)
	def get_words_round(
		settings: Annotated[Settings, Depends(current_settings)],
	) -> WordsRoundResponse:
		with Database(Path(settings.db_path)) as database:
			return build_words_round(settings, database)

	@router.get("/profiles", response_model=list[ProfileResponse])
	def list_profiles(
		settings: Annotated[Settings, Depends(current_settings)],
	) -> list[ProfileResponse]:
		with Database(Path(settings.db_path)) as database:
			return [_profile_response(profile) for profile in database.list_profiles()]

	@router.post("/profiles", response_model=ProfileResponse, status_code=201)
	def create_profile(profile: ProfileRequest, request: Request) -> ProfileResponse:
		store = _store(request)
		db_path = store.settings.db_path
		settings = _profile_settings(profile, db_path)
		with Database(Path(db_path)) as database:
			try:
				created = database.create_profile(
					profile.name,
					settings,
					active=database.active_profile() is None,
				)
			except sqlite3.IntegrityError as error:
				raise HTTPException(status_code=409, detail=PROFILE_NAME_EXISTS_TEXT) from error
			response = _profile_response(created)
		store.refresh()
		return response

	@router.put("/profiles/{profile_id}", response_model=ProfileResponse)
	def update_profile(
		profile_id: int,
		profile: ProfileRequest,
		request: Request,
	) -> ProfileResponse:
		store = _store(request)
		db_path = store.settings.db_path
		with Database(Path(db_path)) as database:
			existing = database.get_profile(profile_id)
			if existing is None:
				raise HTTPException(status_code=404, detail=PROFILE_NOT_FOUND_TEXT)
			settings = _profile_settings(profile, db_path, existing_key=existing.ai_key)
			try:
				updated = database.update_profile(profile_id, profile.name, settings)
			except sqlite3.IntegrityError as error:
				raise HTTPException(status_code=409, detail=PROFILE_NAME_EXISTS_TEXT) from error
			if updated is None:
				raise HTTPException(status_code=404, detail=PROFILE_NOT_FOUND_TEXT)
			response = _profile_response(updated)
		store.refresh()
		return response

	@router.delete("/profiles/{profile_id}", response_model=list[ProfileResponse])
	def delete_profile(profile_id: int, request: Request) -> list[ProfileResponse]:
		store = _store(request)
		db_path = store.settings.db_path
		with Database(Path(db_path)) as database:
			if database.get_profile(profile_id) is None:
				raise HTTPException(status_code=404, detail=PROFILE_NOT_FOUND_TEXT)
			database.delete_profile(profile_id)
			if database.active_profile() is None:
				database.ensure_active_profile(Settings(db_path=db_path))
			responses = [_profile_response(profile) for profile in database.list_profiles()]
		store.refresh()
		return responses

	@router.post("/profiles/{profile_id}/activate", response_model=ProfileResponse)
	def activate_profile(profile_id: int, request: Request) -> ProfileResponse:
		store = _store(request)
		db_path = store.settings.db_path
		with Database(Path(db_path)) as database:
			activated = database.activate_profile(profile_id)
			if activated is None:
				raise HTTPException(status_code=404, detail=PROFILE_NOT_FOUND_TEXT)
			response = _profile_response(activated)
		store.refresh()
		return response

	return router
