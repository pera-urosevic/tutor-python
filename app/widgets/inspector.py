from rich.text import Text
from textual.message import Message
from textual.widgets import Static

from app.schemas import WordGloss

IDLE_TEXT = "Select a word"
LOADING_TEXT = "Loading gloss..."
PRONUNCIATION_PLACEHOLDER = "(no pronunciation)"


class ShowGloss(Message):
	"""Update the inspector with a gloss, a loading state, or an error.

	When several fields are set, the error wins over loading, and loading wins
	over the gloss.
	"""

	def __init__(
		self,
		gloss: WordGloss | None = None,
		*,
		loading: bool = False,
		error: str | None = None,
	) -> None:
		super().__init__()
		self.gloss = gloss
		self.loading = loading
		self.error = error


class Inspector(Static):
	"""Side panel showing the selected word's gloss or its current state."""

	def __init__(self, *, id: str | None = None) -> None:
		super().__init__(IDLE_TEXT, id=id)

	def on_show_gloss(self, message: ShowGloss) -> None:
		if message.error is not None:
			self.show_error(message.error)
		elif message.loading:
			self.show_loading()
		elif message.gloss is not None:
			self.show_gloss(message.gloss)

	def show_gloss(self, gloss: WordGloss) -> None:
		text = Text()
		text.append(gloss.surface, style="bold")
		text.append(" → ")
		text.append(gloss.translation)
		text.append("\n")
		text.append(gloss.lemma, style="italic")
		text.append(" · ")
		text.append(gloss.pos)
		text.append("\n")
		text.append(gloss.pronunciation or PRONUNCIATION_PLACEHOLDER, style="dim")
		self.update(text)

	def show_loading(self) -> None:
		self.update(Text(LOADING_TEXT, style="dim italic"))

	def show_error(self, error: str) -> None:
		self.update(Text(f"Error: {error}", style="bold red"))
