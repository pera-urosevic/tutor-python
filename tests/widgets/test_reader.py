from typing import cast

import pytest
from rich.text import Text
from textual.app import App, ComposeResult
from textual.widgets import Static

from app.schemas import SentencePayload, StoryPayload
from app.widgets.reader import SELECTED_STYLE, Reader


def make_story() -> StoryPayload:
	return StoryPayload(
		title="El gato",
		target_lang="es",
		native_lang="en",
		sentences=[
			SentencePayload(text="El gato duerme.", glosses=[]),
			SentencePayload(text="La casa es grande.", glosses=[]),
		],
	)


class ReaderHost(App[None]):
	def __init__(self, story: StoryPayload, *, placeholder: str | None = None) -> None:
		super().__init__()
		self.story = story
		self.placeholder = placeholder

	def compose(self) -> ComposeResult:
		yield Reader(self.story, placeholder=self.placeholder)


def empty_story() -> StoryPayload:
	return StoryPayload(title="", target_lang="", native_lang="", sentences=[])


@pytest.fixture
def story() -> StoryPayload:
	return make_story()


def highlighted_words(reader: Reader) -> list[str]:
	words: list[str] = []
	for line in reader.query(Static):
		text = cast(Text, line.content)
		words.extend(
			text.plain[span.start : span.end]
			for span in text.spans
			if str(span.style) == SELECTED_STYLE
		)
	return words


async def test_renders_every_sentence_as_tokenized_word_spans(story: StoryPayload) -> None:
	app = ReaderHost(story)
	async with app.run_test():
		reader = app.query_one(Reader)
		lines = list(reader.query(Static))
		assert [str(line.content) for line in lines] == [
			"El gato duerme.",
			"La casa es grande.",
		]


async def test_cursor_starts_on_the_first_word(story: StoryPayload) -> None:
	app = ReaderHost(story)
	async with app.run_test():
		reader = app.query_one(Reader)
		assert reader.cursor == (0, 0)
		assert reader.sentence_index == 0
		assert reader.token_index == 0


async def test_move_next_advances_and_clamps_at_the_end(story: StoryPayload) -> None:
	app = ReaderHost(story)
	async with app.run_test():
		reader = app.query_one(Reader)
		reader.move_next()
		assert reader.cursor == (0, 1)
		for _ in range(20):
			reader.move_next()
		assert reader.cursor == (1, 3)


async def test_move_prev_moves_back_and_clamps_at_the_start(story: StoryPayload) -> None:
	app = ReaderHost(story)
	async with app.run_test():
		reader = app.query_one(Reader)
		reader.cursor = (1, 2)
		reader.move_prev()
		assert reader.cursor == (1, 1)
		reader.move_prev()
		assert reader.cursor == (1, 0)
		reader.move_prev()
		assert reader.cursor == (0, 2)
		for _ in range(20):
			reader.move_prev()
		assert reader.cursor == (0, 0)


async def test_only_the_selected_word_is_highlighted(story: StoryPayload) -> None:
	app = ReaderHost(story)
	async with app.run_test():
		reader = app.query_one(Reader)
		assert highlighted_words(reader) == ["El"]
		reader.move_next()
		assert highlighted_words(reader) == ["gato"]
		reader.cursor = (1, 2)
		assert highlighted_words(reader) == ["es"]


async def test_selected_token_and_sentence_are_exposed(story: StoryPayload) -> None:
	app = ReaderHost(story)
	async with app.run_test():
		reader = app.query_one(Reader)
		assert reader.selected_token == "El"
		assert reader.selected_sentence is story.sentences[0]
		reader.cursor = (1, 0)
		assert reader.selected_token == "La"
		assert reader.selected_sentence is story.sentences[1]


async def test_empty_story_with_placeholder_renders_it() -> None:
	app = ReaderHost(empty_story(), placeholder="Loading story...")
	async with app.run_test():
		reader = app.query_one(Reader)
		rendered = [str(line.content) for line in reader.query(Static)]
		assert rendered == ["Loading story..."]


async def test_empty_story_without_placeholder_renders_nothing() -> None:
	app = ReaderHost(empty_story())
	async with app.run_test():
		reader = app.query_one(Reader)
		assert list(reader.query(Static)) == []


async def test_show_placeholder_updates_the_text() -> None:
	app = ReaderHost(empty_story(), placeholder="Loading story...")
	async with app.run_test():
		reader = app.query_one(Reader)
		reader.show_placeholder("Generating story...")
		rendered = [str(line.content) for line in reader.query(Static)]
		assert rendered == ["Generating story..."]
