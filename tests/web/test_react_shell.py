import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient


def test_react_page_serves_built_shell(client: TestClient) -> None:
	response = client.get("/react")

	assert response.status_code == 200
	assert response.headers["content-type"].startswith("text/html")
	assert 'id="root"' in response.text
	assert "/static/style.css" in response.text
	script = re.search(r'src="(/static/react/assets/[^"]+\.js)"', response.text)
	assert script is not None

	asset = client.get(script.group(1))
	assert asset.status_code == 200
	assert asset.text


def test_home_page_still_serves_htmx(client: TestClient) -> None:
	response = client.get("/")

	assert response.status_code == 200
	assert "htmx.org" in response.text
	assert "/static/app.js" in response.text


def test_react_page_returns_404_when_build_is_missing(
	client: TestClient, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
	monkeypatch.setattr("app.web.app.REACT_INDEX_FILE", tmp_path / "index.html")

	response = client.get("/react")

	assert response.status_code == 404
	assert response.json() == {"detail": "React frontend build not found"}
