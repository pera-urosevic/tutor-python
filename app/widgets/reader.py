from bisect import bisect_right

from rich.text import Text
from textual.app import ComposeResult
from textual.containers import VerticalScroll
from textual.reactive import reactive
from textual.widgets import Static

from app.schemas import SentencePayload, StoryPayload
from app.text import tokenize

SELECTED_STYLE = "reverse"


class Reader(VerticalScroll):
	"""Keyboard-driven story view with a cursor over (sentence, token)."""

	cursor: reactive[tuple[int, int]] = reactive((0, 0))

	def __init__(
		self,
		story: StoryPayload,
		*,
		id: str | None = None,
		placeholder: str | None = None,
	) -> None:
		super().__init__(id=id)
		self.story = story
		self.placeholder = placeholder
		self._tokens: list[list[str]] = [tokenize(sentence.text) for sentence in story.sentences]
		self._positions: list[tuple[int, int]] = [
			(sentence_index, token_index)
			for sentence_index, tokens in enumerate(self._tokens)
			for token_index in range(len(tokens))
		]
		self._lines: list[Static] = []
		self._placeholder: Static | None = None

	@property
	def sentence_index(self) -> int:
		return self.cursor[0]

	@property
	def token_index(self) -> int:
		return self.cursor[1]

	@property
	def selected_sentence(self) -> SentencePayload | None:
		if 0 <= self.sentence_index < len(self.story.sentences):
			return self.story.sentences[self.sentence_index]
		return None

	@property
	def selected_token(self) -> str | None:
		if 0 <= self.sentence_index < len(self._tokens):
			tokens = self._tokens[self.sentence_index]
			if 0 <= self.token_index < len(tokens):
				return tokens[self.token_index]
		return None

	def compose(self) -> ComposeResult:
		self._lines = []
		self._placeholder = None
		if not self.story.sentences and self.placeholder is not None:
			self._placeholder = Static(Text(self.placeholder, style="dim italic"))
			yield self._placeholder
			return
		for index in range(len(self.story.sentences)):
			line = Static(id=f"sentence-{index}")
			self._lines.append(line)
			yield line

	def show_placeholder(self, text: str) -> None:
		self.placeholder = text
		if self._placeholder is not None:
			self._placeholder.update(Text(text, style="dim italic"))

	def on_mount(self) -> None:
		if self._positions and self.cursor not in self._positions:
			self.cursor = self._positions[0]
		for index in range(len(self._lines)):
			self._show_sentence(index)

	def watch_cursor(self, old: tuple[int, int], new: tuple[int, int]) -> None:
		if not self._lines:
			return
		self._show_sentence(old[0])
		if new[0] != old[0]:
			self._show_sentence(new[0])

	def sentence_text(self, sentence_index: int) -> Text:
		text = Text()
		for token_index, token in enumerate(self._tokens[sentence_index]):
			if token_index:
				text.append(" ")
			style = SELECTED_STYLE if self.cursor == (sentence_index, token_index) else None
			text.append(token, style=style)
		return text

	def move_next(self) -> None:
		if not self._positions:
			return
		index = bisect_right(self._positions, self.cursor) - 1
		if index < 0:
			self.cursor = self._positions[0]
			return
		self.cursor = self._positions[min(index + 1, len(self._positions) - 1)]

	def move_prev(self) -> None:
		if not self._positions:
			return
		index = bisect_right(self._positions, self.cursor) - 1
		if index <= 0:
			self.cursor = self._positions[0]
		else:
			self.cursor = self._positions[index - 1]

	def _show_sentence(self, index: int) -> None:
		if 0 <= index < len(self._lines):
			self._lines[index].update(self.sentence_text(index), layout=False)
