from io import BytesIO
from typing import cast

import pytest
from fastapi.testclient import TestClient

from backend.config import Settings
from backend.schemas import SentencePayload, StoryPayload, WordGloss
from backend.web.app import create_app
from backend.web.service import (
	DEFAULT_UPLOAD_TITLE,
	MAX_NEW_WORDS,
	MAX_UPLOAD_SIZE_BYTES,
	StoryGenerator,
	UploadError,
	build_uploaded_story,
	count_new_words,
	read_uploaded_text,
)


def test_read_uploaded_text_accepts_utf8_with_bom() -> None:
	text = read_uploaded_text("cuento.txt", BytesIO(b"\xef\xbb\xbfHola.\r\nMundo."))
	assert text == "Hola.\r\nMundo."


def test_read_uploaded_text_accepts_file_at_size_limit() -> None:
	content = b"a" * MAX_UPLOAD_SIZE_BYTES
	assert read_uploaded_text("max.txt", BytesIO(content)) == "a" * MAX_UPLOAD_SIZE_BYTES


def test_read_uploaded_text_rejects_non_txt() -> None:
	with pytest.raises(UploadError) as error:
		read_uploaded_text("cuento.md", BytesIO(b"Hola."))
	assert error.value.status_code == 400
	assert error.value.detail == "Only .txt files are supported."


def test_read_uploaded_text_rejects_invalid_utf8() -> None:
	with pytest.raises(UploadError) as error:
		read_uploaded_text("cuento.txt", BytesIO(b"\xff\xfe"))
	assert error.value.status_code == 400
	assert error.value.detail == "The file is not valid UTF-8 text."


@pytest.mark.parametrize("content", [b"", b" \n\t "])
def test_read_uploaded_text_rejects_empty_file(content: bytes) -> None:
	with pytest.raises(UploadError) as error:
		read_uploaded_text("cuento.txt", BytesIO(content))
	assert error.value.status_code == 400
	assert error.value.detail == "The file is empty."


def test_read_uploaded_text_rejects_file_over_size_limit() -> None:
	content = b"a" * (MAX_UPLOAD_SIZE_BYTES + 1)
	with pytest.raises(UploadError) as error:
		read_uploaded_text("cuento.txt", BytesIO(content))
	assert error.value.status_code == 413
	assert error.value.detail == "The file is too large."


def test_build_uploaded_story_splits_sentences_and_title(settings: Settings) -> None:
	story = build_uploaded_story(settings, "mi cuento.txt", "Hola.\n\n¿Cómo estás?")
	assert story.title == "mi cuento"
	assert story.target_lang == settings.target_lang
	assert story.native_lang == settings.native_lang
	assert [sentence.text for sentence in story.sentences] == ["Hola.", "¿Cómo estás?"]
	assert all(sentence.glosses == [] for sentence in story.sentences)
	untitled = build_uploaded_story(settings, "", "Hola.")
	assert untitled.title == DEFAULT_UPLOAD_TITLE


def test_count_new_words_counts_distinct_normalized_unresolved_tokens(
	settings: Settings,
) -> None:
	story = build_uploaded_story(settings, "cuento.txt", "Hola, hola. ... Mundo.")
	assert count_new_words(story) == 2

	gloss = WordGloss(surface="Hola", lemma="hola", translation="hello", pos="INTJ")
	glossed = StoryPayload(
		title="Saludo",
		target_lang=settings.target_lang,
		native_lang=settings.native_lang,
		sentences=[SentencePayload(text="Hola, mundo.", glosses=[gloss])],
	)
	assert count_new_words(glossed) == 1


def test_upload_endpoint_rejects_invalid_files_and_over_limits(settings: Settings) -> None:
	app = create_app(settings)
	with TestClient(app, base_url="http://127.0.0.1") as client:
		wrong_type = client.post(
			"/api/story/upload",
			files={"story_file": ("cuento.md", b"Hola.", "text/plain")},
		)
		assert wrong_type.status_code == 400

		invalid_utf8 = client.post(
			"/api/story/upload",
			files={"story_file": ("cuento.txt", b"\xff\xfe", "text/plain")},
		)
		assert invalid_utf8.status_code == 400

		empty = client.post(
			"/api/story/upload",
			files={"story_file": ("cuento.txt", b" \n", "text/plain")},
		)
		assert empty.status_code == 400

		too_large = client.post(
			"/api/story/upload",
			files={
				"story_file": (
					"cuento.txt",
					b"a" * (MAX_UPLOAD_SIZE_BYTES + 1),
					"text/plain",
				)
			},
		)
		assert too_large.status_code == 413

		too_many = " ".join(f"palabra{i}" for i in range(MAX_NEW_WORDS + 1)).encode()
		too_many_words = client.post(
			"/api/story/upload",
			files={"story_file": ("cuento.txt", too_many, "text/plain")},
		)
		assert too_many_words.status_code == 413


def test_upload_endpoint_accepts_limit_and_starts_background_glossing(
	settings: Settings,
	monkeypatch: pytest.MonkeyPatch,
) -> None:
	captured: list[StoryPayload] = []

	def fake_start_glossing(_self: StoryGenerator, story: StoryPayload) -> bool:
		captured.append(story)
		return True

	monkeypatch.setattr(StoryGenerator, "start_glossing", fake_start_glossing)
	app = create_app(settings)
	content = " ".join(f"palabra{i}" for i in range(MAX_NEW_WORDS)).encode()
	with TestClient(app, base_url="http://127.0.0.1") as client:
		response = client.post(
			"/api/story/upload",
			files={"story_file": ("cuento.txt", content, "text/plain")},
		)
	assert response.status_code == 200
	payload = cast(dict[str, object], response.json())
	assert payload["state"] == "generating"
	assert len(captured) == 1
	assert count_new_words(captured[0]) == MAX_NEW_WORDS
