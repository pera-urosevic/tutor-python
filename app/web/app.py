from pathlib import Path

import uvicorn
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, Response
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.config import Settings, load_config
from app.db import Database
from app.text import tokenize

APP_TITLE = "Tutor"
PACKAGE_DIR = Path(__file__).parent
TEMPLATES_DIR = PACKAGE_DIR / "templates"
STATIC_DIR = PACKAGE_DIR / "static"


def create_app(settings: Settings | None = None) -> FastAPI:
	resolved_settings = settings if settings is not None else load_config()
	application = FastAPI(title=APP_TITLE)
	application.state.settings = resolved_settings
	application.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")
	templates = Jinja2Templates(directory=str(TEMPLATES_DIR))

	@application.get("/", response_class=HTMLResponse)
	def index(request: Request) -> Response:
		database = Database(Path(resolved_settings.db_path))
		try:
			story = database.latest_story()
		finally:
			database.close()
		sentences = (
			[
				{"index": sentence_index, "tokens": tokenize(sentence.text)}
				for sentence_index, sentence in enumerate(story.sentences)
			]
			if story is not None
			else []
		)
		context = {"title": APP_TITLE, "story": story, "sentences": sentences}
		return templates.TemplateResponse(request, "index.html", context)

	return application


def main() -> None:
	uvicorn.run(create_app(), host="127.0.0.1", port=8000)
