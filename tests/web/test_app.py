from fastapi.testclient import TestClient

from backend.config import Settings
from backend.web.api import (
	MAX_REQUEST_BODY_BYTES,
	REQUEST_TOO_LARGE_TEXT,
	UNTRUSTED_ORIGIN_TEXT,
)
from backend.web.app import create_app


def test_host_allowlist_accepts_loopback_and_rejects_other_hosts(settings: Settings) -> None:
	app = create_app(settings)
	for base_url in ("http://127.0.0.1", "http://localhost", "http://localhost:5173"):
		with TestClient(app, base_url=base_url) as client:
			assert client.get("/api/profiles").status_code == 200
	with TestClient(app, base_url="http://evil.example") as client:
		response = client.get("/api/profiles")
	assert response.status_code == 400


def test_origin_guard_rejects_untrusted_non_safe_mutations(settings: Settings) -> None:
	app = create_app(settings)
	with TestClient(app, base_url="http://127.0.0.1") as client:
		blocked = client.post(
			"/api/select",
			json={"sentence": 0, "token": 0},
			headers={"origin": "http://evil.example"},
		)
		assert blocked.status_code == 403
		assert blocked.json()["detail"] == UNTRUSTED_ORIGIN_TEXT

		null_origin = client.post(
			"/api/select",
			json={"sentence": 0, "token": 0},
			headers={"origin": "null"},
		)
		assert null_origin.status_code == 403

		for origin in ("http://localhost:5173", "https://127.0.0.1:8443"):
			allowed = client.post(
				"/api/select",
				json={"sentence": 0, "token": 0},
				headers={"origin": origin},
			)
			assert allowed.status_code == 404

		safe = client.get("/api/profiles", headers={"origin": "http://evil.example"})
		assert safe.status_code == 200


def test_declared_body_size_guard_returns_413(settings: Settings) -> None:
	app = create_app(settings)
	with TestClient(app, base_url="http://127.0.0.1") as client:
		response = client.post(
			"/api/select",
			content=b"{}",
			headers={
				"content-type": "application/json",
				"content-length": str(MAX_REQUEST_BODY_BYTES + 1),
			},
		)
	assert response.status_code == 413
	assert response.json()["detail"] == REQUEST_TOO_LARGE_TEXT
