from pathlib import Path

import uvicorn
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware

from backend.config import Settings, SettingsStore, bootstrap_db_path
from backend.web.api import create_api_router
from backend.web.service import StoryGenerator

APP_TITLE = "Tutor"
PACKAGE_DIR = Path(__file__).parent
STATIC_DIR = PACKAGE_DIR / "static"
REACT_INDEX_FILE = STATIC_DIR / "react" / "index.html"
ALLOWED_HOSTS = ("127.0.0.1", "localhost")


def create_app(settings: Settings | None = None) -> FastAPI:
	if settings is None:
		db_path = bootstrap_db_path()
		defaults: Settings | None = None
	else:
		db_path = settings.db_path
		defaults = settings
	settings_store = SettingsStore.open(db_path, defaults=defaults)
	generator = StoryGenerator(settings_store)
	application = FastAPI(title=APP_TITLE)
	application.state.settings_store = settings_store
	application.state.generator = generator
	application.add_middleware(
		TrustedHostMiddleware,
		allowed_hosts=list(ALLOWED_HOSTS),
	)
	if STATIC_DIR.is_dir():
		application.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")
	application.include_router(create_api_router())

	@application.get("/")
	def index() -> FileResponse:
		if not REACT_INDEX_FILE.is_file():
			raise HTTPException(status_code=404, detail="React frontend build not found")
		return FileResponse(REACT_INDEX_FILE)

	return application


def main() -> None:
	settings = Settings(db_path=bootstrap_db_path())
	uvicorn.run(create_app(settings), host="127.0.0.1", port=33733)
