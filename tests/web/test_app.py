import runpy
import tomllib
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.web.app import APP_TITLE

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


def test_project_declares_both_scripts() -> None:
	with (PROJECT_ROOT / "pyproject.toml").open("rb") as file:
		pyproject = tomllib.load(file)

	scripts = pyproject["project"]["scripts"]
	assert scripts["tutor"] == "app.web.app:main"
	assert scripts["tutor-web"] == "app.web.app:main"


def test_main_module_calls_web_main() -> None:
	with patch("app.web.app.main") as main:
		runpy.run_module("app.__main__", run_name="__main__")
	main.assert_called_once_with()
