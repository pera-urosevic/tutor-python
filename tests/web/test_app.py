import runpy
import tomllib
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from backend.config import Settings
from backend.web.app import APP_TITLE, create_app, create_server_app

PROJECT_ROOT = Path(__file__).resolve().parents[2]


def test_home_page_returns_title(client: TestClient) -> None:
	response = client.get("/")

	assert response.status_code == 200
	assert response.headers["content-type"].startswith("text/html")
	assert APP_TITLE in response.text


def test_home_page_links_icon_set(client: TestClient) -> None:
	response = client.get("/")

	assert response.status_code == 200
	for path in (
		"/static/favicon.ico",
		"/static/favicon-32x32.png",
		"/static/favicon-16x16.png",
		"/static/apple-touch-icon.png",
		"/static/site.webmanifest",
	):
		assert f'href="{path}"' in response.text


def test_web_manifest_is_served(client: TestClient) -> None:
	response = client.get("/static/site.webmanifest")

	assert response.status_code == 200
	manifest = response.json()
	assert manifest["name"] == "Tutor"
	assert manifest["short_name"] == "Tutor"
	assert manifest["icons"][0]["src"] == "/static/android-chrome-192x192.png"


def test_project_declares_both_scripts() -> None:
	with (PROJECT_ROOT / "pyproject.toml").open("rb") as file:
		pyproject = tomllib.load(file)

	scripts = pyproject["project"]["scripts"]
	assert scripts["tutor"] == "backend.web.app:main"
	assert scripts["tutor-web"] == "backend.web.app:main"


def test_main_module_calls_web_main() -> None:
	with patch("backend.web.app.main") as main:
		runpy.run_module("backend.__main__", run_name="__main__")
	main.assert_called_once_with()


def test_server_app_accepts_loopback_host(tmp_path: Path) -> None:
	settings = Settings(db_path=str(tmp_path / "tutor.db"))
	with TestClient(create_server_app(settings), base_url="http://127.0.0.1:33733") as client:
		response = client.get("/api/story")

	assert response.status_code == 200


def test_server_app_rejects_foreign_host(tmp_path: Path) -> None:
	settings = Settings(db_path=str(tmp_path / "tutor.db"))
	with TestClient(create_server_app(settings), base_url="http://evil.test") as client:
		response = client.get("/api/story")

	assert response.status_code == 400


def test_story_request_with_blank_ai_settings_returns_4xx(tmp_path: Path) -> None:
	settings = Settings(db_path=str(tmp_path / "tutor.db"))
	with TestClient(create_app(settings)) as client:
		response = client.post("/api/story/regenerate", json={})

	assert response.status_code == 400
	assert "ai_url, ai_key" in response.json()["detail"]


def test_story_request_with_ai_settings_starts_generation(tmp_path: Path) -> None:
	settings = Settings(
		db_path=str(tmp_path / "tutor.db"),
		ai_url="http://127.0.0.1:1234/v1",
		ai_key="secret",
	)
	with TestClient(create_app(settings)) as client:
		response = client.post("/api/story/regenerate", json={})

	assert response.status_code == 200
	assert response.json()["state"] == "generating"
