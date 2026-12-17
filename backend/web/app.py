from pathlib import Path

import uvicorn
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware
from starlette.types import ASGIApp

from backend.config import Settings, SettingsStore, load_config
from backend.web.api import create_api_router
from backend.web.service import StoryGenerator

APP_TITLE = "Tutor"
PACKAGE_DIR = Path(__file__).parent
STATIC_DIR = PACKAGE_DIR / "static"
REACT_INDEX_FILE = STATIC_DIR / "react" / "index.html"
ALLOWED_HOSTS = ("127.0.0.1", "localhost")


def create_app(settings: Settings | None = None) -> FastAPI:
	resolved_settings = settings if settings is not None else load_config()
	settings_store = SettingsStore(resolved_settings)
	generator = StoryGenerator(resolved_settings, settings_store)
	application = FastAPI(title=APP_TITLE)
	application.state.settings_store = settings_store
	application.state.settings = resolved_settings
	application.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")
	application.include_router(create_api_router(resolved_settings, generator))

	@application.get("/")
	def index() -> FileResponse:
		if not REACT_INDEX_FILE.is_file():
			raise HTTPException(status_code=404, detail="React frontend build not found")
		return FileResponse(REACT_INDEX_FILE)

	return application


def create_server_app(settings: Settings) -> ASGIApp:
	"""Wrap the app with the Host allowlist used by the real server."""
	application: ASGIApp = create_app(settings)
	return TrustedHostMiddleware(application, allowed_hosts=list(ALLOWED_HOSTS))


def main() -> None:
	settings = load_config()
	uvicorn.run(create_server_app(settings), host="127.0.0.1", port=33733)
