import runpy
import tomllib
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from backend.web.app import APP_TITLE

PROJECT_ROOT = Path(__file__).resolve().parents[2]


def test_home_page_returns_title(client: TestClient) -> None:
	response = client.get("/")

	assert response.status_code == 200
	assert response.headers["content-type"].startswith("text/html")
	assert APP_TITLE in response.text


def test_static_stylesheet_is_served(client: TestClient) -> None:
	response = client.get("/static/style.css")

	assert response.status_code == 200
	assert response.headers["content-type"].startswith("text/css")
	assert response.text


def test_stylesheet_follows_desktop_color_scheme(client: TestClient) -> None:
	response = client.get("/static/style.css")

	assert response.status_code == 200
	assert "color-scheme: light dark" in response.text
	assert "@media (prefers-color-scheme: dark)" in response.text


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
