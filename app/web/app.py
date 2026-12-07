import logging
from pathlib import Path

import uvicorn
from fastapi import FastAPI, Form, HTTPException, Request
from fastapi.responses import FileResponse, HTMLResponse, Response
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.config import Settings, load_config
from app.db import Database
from app.schemas import StoryPayload
from app.text import tokenize
from app.web.service import (
	AUDIO_ERROR_TEXT,
	IDLE_TEXT,
	LOOKUP_ERROR_TEXT,
	StoryGenerator,
	audio_path,
	find_gloss,
	lookup_missing_gloss,
)

logger = logging.getLogger(__name__)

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


def _story_context(story: StoryPayload | None, state: str, direction: str) -> dict[str, object]:
	return {
		"story": story,
		"sentences": _sentences(story),
		"idle_text": IDLE_TEXT,
		"state": state,
		"direction": direction,
	}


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
		context = {
			"title": APP_TITLE,
			**_story_context(story, _story_state(generator, story), resolved_settings.direction),
		}
		return templates.TemplateResponse(request, "index.html", context)

	@application.get("/story", response_class=HTMLResponse)
	def story(request: Request) -> Response:
		story = _latest_story(resolved_settings)
		if story is None and generator.status in ("idle", "ready"):
			generator.start()
		context = _story_context(story, _story_state(generator, story), resolved_settings.direction)
		return templates.TemplateResponse(request, "partials/story_body.html", context)

	@application.post("/story/regenerate", response_class=HTMLResponse)
	def regenerate(request: Request) -> Response:
		generator.start()
		context = _story_context(None, "generating", resolved_settings.direction)
		return templates.TemplateResponse(request, "partials/story_body.html", context)

	@application.post("/select", response_class=HTMLResponse)
	def select(
		request: Request,
		sentence: int = Form(...),
		token: int = Form(...),
	) -> Response:
		story = _latest_story(resolved_settings)
		if story is None or not 0 <= sentence < len(story.sentences):
			raise HTTPException(status_code=404, detail="Sentence not found")
		selected_sentence = story.sentences[sentence]
		tokens = tokenize(selected_sentence.text)
		if not 0 <= token < len(tokens):
			raise HTTPException(status_code=404, detail="Word not found")
		surface = tokens[token]
		gloss = find_gloss(selected_sentence, surface)
		error: str | None = None
		if gloss is None:
			try:
				gloss = lookup_missing_gloss(resolved_settings, selected_sentence.text, surface)
			except Exception:
				logger.exception("Gloss lookup failed for %r", surface)
			if gloss is None:
				error = LOOKUP_ERROR_TEXT
		context = {
			"idle_text": IDLE_TEXT,
			"gloss": gloss,
			"error": error,
			"lookup_request": {"sentence": sentence, "token": token},
			"oob_word": {"sentence": sentence, "token": token, "text": surface},
			"direction": resolved_settings.direction,
		}
		return templates.TemplateResponse(request, "partials/inspector.html", context)

	@application.get("/audio")
	def audio(text: str) -> Response:
		cleaned = text.strip()
		if not cleaned:
			raise HTTPException(status_code=400, detail="The text parameter must not be empty")
		path = audio_path(resolved_settings, cleaned)
		if path is None:
			return Response(AUDIO_ERROR_TEXT, status_code=503, media_type="text/plain")
		return FileResponse(path, media_type="audio/wav")

	return application


def main() -> None:
	uvicorn.run(create_app(), host="127.0.0.1", port=33733)
