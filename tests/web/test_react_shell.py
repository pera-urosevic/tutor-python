import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

RETIRED_ROUTES = [
	("GET", "/story"),
	("POST", "/story/regenerate"),
	("POST", "/story/upload"),
	("GET", "/story/select"),
	("POST", "/story/delete"),
	("POST", "/select"),
	("POST", "/translation/check"),
]


def test_home_page_serves_built_shell(client: TestClient) -> None:
	response = client.get("/")

	assert response.status_code == 200
	assert response.headers["content-type"].startswith("text/html")
	assert 'id="root"' in response.text
	assert "/static/style.css" in response.text
	script = re.search(r'src="(/static/react/assets/[^"]+\.js)"', response.text)
	assert script is not None

	asset = client.get(script.group(1))
	assert asset.status_code == 200
	assert asset.text


@pytest.mark.parametrize(("method", "path"), RETIRED_ROUTES)
def test_retired_html_routes_return_404(client: TestClient, method: str, path: str) -> None:
	response = client.request(method, path)

	assert response.status_code == 404


def test_home_page_returns_404_when_build_is_missing(
	client: TestClient, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
	monkeypatch.setattr("backend.web.app.REACT_INDEX_FILE", tmp_path / "index.html")

	response = client.get("/")

	assert response.status_code == 404
	assert response.json() == {"detail": "React frontend build not found"}
