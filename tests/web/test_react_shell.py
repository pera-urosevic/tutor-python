import re
from typing import cast

from fastapi.testclient import TestClient

from backend.config import Settings
from backend.web.app import REACT_INDEX_FILE, create_app


def test_root_serves_react_index_when_built_or_returns_404(settings: Settings) -> None:
	app = create_app(settings)
	with TestClient(app, base_url="http://127.0.0.1") as client:
		response = client.get("/")
		if REACT_INDEX_FILE.is_file():
			assert response.status_code == 200
			assert response.headers["content-type"].startswith("text/html")
			assets = re.findall(r'(?:src|href)="(/static/[^"]+)"', response.text)
			assert "/static/react/assets/" in response.text
			for asset in assets:
				assert client.get(asset).status_code == 200, asset
		else:
			assert response.status_code == 404
			assert response.json()["detail"] == "React frontend build not found"


def test_static_assets_are_mounted(settings: Settings) -> None:
	app = create_app(settings)
	with TestClient(app, base_url="http://127.0.0.1") as client:
		response = client.get("/static/site.webmanifest")
		assert response.status_code == 200
		assert response.headers["content-type"].startswith("application/manifest+json")
		manifest = cast(dict[str, object], response.json())
		icons = cast(list[dict[str, object]], manifest["icons"])
		assert len(icons) > 0
		for icon in icons:
			icon_response = client.get(cast(str, icon["src"]))
			assert icon_response.status_code == 200
			assert icon_response.headers["content-type"] == "image/png"
