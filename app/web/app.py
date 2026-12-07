from pathlib import Path

import uvicorn
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, Response
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.config import Settings, load_config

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
		return templates.TemplateResponse(request, "index.html", {"title": APP_TITLE})

	return application


def main() -> None:
	uvicorn.run(create_app(), host="127.0.0.1", port=8000)
