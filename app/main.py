from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal

from app.schemas import SentencePayload, StoryPayload, WordGloss
from app.text import normalize
from app.widgets.inspector import IDLE_TEXT, Inspector, ShowGloss
from app.widgets.reader import Reader

SAMPLE_STORY = StoryPayload(
	title="El gato",
	target_lang="es",
	native_lang="en",
	sentences=[
		SentencePayload(
			text="El gato duerme.",
			glosses=[
				WordGloss(surface="El", lemma="el", translation="the", pos="article"),
				WordGloss(
					surface="gato",
					lemma="gato",
					translation="cat",
					pos="noun",
					pronunciation="ˈɡa.to",
				),
				WordGloss(surface="duerme", lemma="dormir", translation="sleeps", pos="verb"),
			],
		),
		SentencePayload(
			text="La casa es grande.",
			glosses=[
				WordGloss(surface="La", lemma="el", translation="the", pos="article"),
				WordGloss(
					surface="casa",
					lemma="casa",
					translation="house",
					pos="noun",
					pronunciation="ˈka.sa",
				),
				WordGloss(surface="es", lemma="ser", translation="is", pos="verb"),
				WordGloss(surface="grande", lemma="grande", translation="big", pos="adjective"),
			],
		),
	],
)


class FocusableInspector(Inspector):
	"""Inspector that can receive keyboard focus."""

	can_focus = True


class TutorApp(App[None]):
	"""TUI shell pairing the story reader with the word inspector."""

	CSS = """
	#reader {
		width: 2fr;
	}
	#inspector {
		width: 1fr;
	}
	"""

	BINDINGS = [
		Binding("q", "quit", "Quit"),
		Binding("tab", "focus_inspector", "Inspector", priority=True),
		Binding("left", "cursor_prev", "Previous word", priority=True),
		Binding("right", "cursor_next", "Next word", priority=True),
		Binding("n", "cursor_next", "Next word", priority=True),
		Binding("p", "cursor_prev", "Previous word", priority=True),
	]

	def __init__(self, story: StoryPayload | None = None) -> None:
		super().__init__()
		self.story = story if story is not None else SAMPLE_STORY

	def compose(self) -> ComposeResult:
		with Horizontal():
			yield Reader(self.story, id="reader")
			yield FocusableInspector(id="inspector")

	@property
	def reader(self) -> Reader:
		return self.query_one(Reader)

	@property
	def inspector(self) -> Inspector:
		return self.query_one(Inspector)

	def action_focus_inspector(self) -> None:
		self.inspector.focus()

	def action_cursor_next(self) -> None:
		self.reader.move_next()
		self._sync_inspector()

	def action_cursor_prev(self) -> None:
		self.reader.move_prev()
		self._sync_inspector()

	def _sync_inspector(self) -> None:
		gloss = self._selected_gloss()
		if gloss is None:
			self.inspector.update(IDLE_TEXT)
		else:
			self.inspector.post_message(ShowGloss(gloss))

	def _selected_gloss(self) -> WordGloss | None:
		sentence = self.reader.selected_sentence
		token = self.reader.selected_token
		if sentence is None or token is None:
			return None
		surface = normalize(token)
		for gloss in sentence.glosses:
			if gloss.normalized_surface == surface:
				return gloss
		return None


def main() -> None:
	TutorApp(SAMPLE_STORY).run()


if __name__ == "__main__":
	main()
