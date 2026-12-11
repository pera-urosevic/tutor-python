from pathlib import Path
from typing import Annotated
from urllib.parse import quote

import uvicorn
from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import HTMLResponse, Response
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.config import Settings, load_config
from app.db import Database, StorySummary
from app.schemas import StoryPayload
from app.text import tokenize
from app.web.service import (
	IDLE_TEXT,
	LOOKUP_ERROR_TEXT,
	TRANSLATION_EMPTY_TEXT,
	TRANSLATION_ERROR_TEXT,
	UPLOAD_ERROR_TEXT,
	StoryGenerator,
	build_uploaded_story,
	check_story_translation,
	find_gloss,
)

APP_TITLE = "Tutor"
PACKAGE_DIR = Path(__file__).parent
TEMPLATES_DIR = PACKAGE_DIR / "templates"
STATIC_DIR = PACKAGE_DIR / "static"


def _latest_story(settings: Settings) -> StoryPayload | None:
	database = Database(Path(settings.db_path))
	try:
		return database.latest_story()
	finally:
		database.close()


def _story_summaries(settings: Settings) -> list[StorySummary]:
	database = Database(Path(settings.db_path))
	try:
		return database.list_stories()
	finally:
		database.close()


def _selected_story_id(story: StoryPayload | None, stories: list[StorySummary]) -> int | None:
	if story is None or not stories:
		return None
	return stories[0].id


def _sentences(story: StoryPayload | None) -> list[dict[str, object]]:
	if story is None:
		return []
	return [
		{"index": sentence_index, "tokens": tokenize(sentence.text)}
		for sentence_index, sentence in enumerate(story.sentences)
	]


def _story_state(generator: StoryGenerator, story: StoryPayload | None) -> str:
	if generator.status == "running":
		return "generating"
	if generator.status == "error":
		return "error"
	if story is not None:
		return "ready"
	return "generating"


def _story_context(
	story: StoryPayload | None,
	state: str,
	direction: str,
	stories: list[StorySummary],
	selected_story_id: int | None,
	picker_oob: bool = False,
) -> dict[str, object]:
	return {
		"story": story,
		"sentences": _sentences(story),
		"idle_text": IDLE_TEXT,
		"state": state,
		"direction": direction,
		"stories": stories,
		"selected_story_id": selected_story_id,
		"picker_oob": picker_oob,
	}


def _read_uploaded_text(upload: UploadFile) -> str | None:
	filename = upload.filename or ""
	if not filename.lower().endswith(".txt"):
		return None
	try:
		text = upload.file.read().decode("utf-8")
	except UnicodeDecodeError:
		return None
	if not text.strip():
		return None
	return text


def create_app(settings: Settings | None = None) -> FastAPI:
	resolved_settings = settings if settings is not None else load_config()
	generator = StoryGenerator(resolved_settings)
	application = FastAPI(title=APP_TITLE)
	application.state.settings = resolved_settings
	application.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")
	templates = Jinja2Templates(directory=str(TEMPLATES_DIR))

	@application.get("/", response_class=HTMLResponse)
	def index(request: Request) -> Response:
		story = _latest_story(resolved_settings)
		if story is None and generator.status != "error":
			generator.start()
		stories = _story_summaries(resolved_settings)
		context = {
			"title": APP_TITLE,
			**_story_context(
				story,
				_story_state(generator, story),
				resolved_settings.direction,
				stories,
				_selected_story_id(story, stories),
			),
		}
		return templates.TemplateResponse(request, "index.html", context)

	@application.get("/story", response_class=HTMLResponse)
	def story(request: Request) -> Response:
		story = _latest_story(resolved_settings)
		if story is None and generator.status in ("idle", "ready"):
			generator.start()
		stories = _story_summaries(resolved_settings)
		context = _story_context(
			story,
			_story_state(generator, story),
			resolved_settings.direction,
			stories,
			_selected_story_id(story, stories),
			picker_oob=True,
		)
		return templates.TemplateResponse(request, "partials/story_body.html", context)

	@application.post("/story/regenerate", response_class=HTMLResponse)
	def regenerate(request: Request, topic: str = Form("")) -> Response:
		generator.start(topic.strip() or None)
		stories = _story_summaries(resolved_settings)
		context = _story_context(
			None, "generating", resolved_settings.direction, stories, None, picker_oob=True
		)
		return templates.TemplateResponse(request, "partials/story_body.html", context)

	@application.post("/story/upload", response_class=HTMLResponse)
	def upload_story(request: Request, story_file: Annotated[UploadFile, File()]) -> Response:
		story = _latest_story(resolved_settings)
		stories = _story_summaries(resolved_settings)
		text = _read_uploaded_text(story_file)
		if text is None:
			state = "ready" if story is not None else _story_state(generator, story)
			context = _story_context(
				story,
				state,
				resolved_settings.direction,
				stories,
				_selected_story_id(story, stories),
				picker_oob=True,
			)
			context["upload_error"] = UPLOAD_ERROR_TEXT
			return templates.TemplateResponse(request, "partials/story_body.html", context)
		payload = build_uploaded_story(resolved_settings, story_file.filename or "", text)
		generator.start_glossing(payload)
		context = _story_context(
			None, "generating", resolved_settings.direction, stories, None, picker_oob=True
		)
		return templates.TemplateResponse(request, "partials/story_body.html", context)

	@application.get("/story/select", response_class=HTMLResponse)
	def select_story(request: Request, story_id: int) -> Response:
		database = Database(Path(resolved_settings.db_path))
		try:
			story = database.get_story(story_id)
			stories = database.list_stories()
		finally:
			database.close()
		if story is None:
			raise HTTPException(status_code=404, detail="Story not found")
		context = _story_context(
			story, "ready", resolved_settings.direction, stories, story_id, picker_oob=True
		)
		return templates.TemplateResponse(request, "partials/story_body.html", context)

	@application.post("/story/delete", response_class=HTMLResponse)
	def delete_story(request: Request, story_id: int = Form(...)) -> Response:
		database = Database(Path(resolved_settings.db_path))
		try:
			database.delete_story(story_id)
			story = database.latest_story()
			stories = database.list_stories()
		finally:
			database.close()
		if story is None and generator.status != "error":
			generator.start()
		context = _story_context(
			story,
			_story_state(generator, story),
			resolved_settings.direction,
			stories,
			_selected_story_id(story, stories),
			picker_oob=True,
		)
		return templates.TemplateResponse(request, "partials/story_body.html", context)

	@application.post("/select", response_class=HTMLResponse)
	def select(
		request: Request,
		sentence: int = Form(...),
		token: int = Form(...),
		story_id: int | None = Form(None),
	) -> Response:
		if story_id is None:
			story = _latest_story(resolved_settings)
		else:
			database = Database(Path(resolved_settings.db_path))
			try:
				story = database.get_story(story_id)
			finally:
				database.close()
		if story is None:
			raise HTTPException(status_code=404, detail="Story not found")
		if not 0 <= sentence < len(story.sentences):
			raise HTTPException(status_code=404, detail="Sentence not found")
		selected_sentence = story.sentences[sentence]
		tokens = tokenize(selected_sentence.text)
		if not 0 <= token < len(tokens):
			raise HTTPException(status_code=404, detail="Word not found")
		surface = tokens[token]
		lookup_link = (
			resolved_settings.lookup_url.replace("{word}", quote(surface))
			if resolved_settings.lookup_url
			else None
		)
		sentence_lookup_link = (
			resolved_settings.lookup_url.replace("{word}", quote(selected_sentence.text))
			if resolved_settings.lookup_url
			else None
		)
		gloss = find_gloss(selected_sentence, surface)
		error = LOOKUP_ERROR_TEXT if gloss is None else None
		context = {
			"idle_text": IDLE_TEXT,
			"gloss": gloss,
			"error": error,
			"lookup_link": lookup_link,
			"sentence_lookup_link": sentence_lookup_link,
			"word_text": surface,
			"sentence_text": selected_sentence.text,
			"oob_word": {
				"sentence": sentence,
				"token": token,
				"text": surface,
				"story_id": story_id,
			},
			"direction": resolved_settings.direction,
		}
		return templates.TemplateResponse(request, "partials/inspector.html", context)

	@application.post("/translation/check", response_class=HTMLResponse)
	def check_translation(
		request: Request,
		translation: str = Form(""),
		story_id: int | None = Form(None),
	) -> Response:
		if story_id is None:
			story = _latest_story(resolved_settings)
		else:
			database = Database(Path(resolved_settings.db_path))
			try:
				story = database.get_story(story_id)
			finally:
				database.close()
		if story is None:
			raise HTTPException(status_code=404, detail="Story not found")
		text = translation.strip()
		context: dict[str, object] = {}
		if not text:
			context["error"] = TRANSLATION_EMPTY_TEXT
		else:
			feedback = check_story_translation(resolved_settings, story, text)
			if feedback is None:
				context["error"] = TRANSLATION_ERROR_TEXT
			else:
				context["feedback"] = feedback
		return templates.TemplateResponse(request, "partials/translation_feedback.html", context)

	return application


def main() -> None:
	uvicorn.run(create_app(), host="127.0.0.1", port=33733)
