import logging
from pathlib import Path

from textual import work
from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal

from app.audio import PlaybackResult, cache_path, play, playback_available, synthesize
from app.chains import lookup_gloss
from app.config import Settings, load_config
from app.db import Database
from app.schemas import SentencePayload, StoryPayload, WordGloss
from app.text import normalize, tokenize
from app.widgets.inspector import IDLE_TEXT, Inspector, ShowGloss
from app.widgets.reader import Reader

logger = logging.getLogger(__name__)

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


def _find_gloss(sentence: SentencePayload, token: str) -> WordGloss | None:
	surface = normalize(token)
	for gloss in sentence.glosses:
		if gloss.normalized_surface == surface:
			return gloss
	return None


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
		Binding("enter", "pronounce", "Pronounce"),
		Binding("s", "read_sentence", "Read sentence"),
	]

	def __init__(
		self,
		story: StoryPayload | None = None,
		*,
		settings: Settings | None = None,
	) -> None:
		super().__init__()
		self.story = story if story is not None else SAMPLE_STORY
		self.settings = settings if settings is not None else Settings()

	def compose(self) -> ComposeResult:
		with Horizontal():
			yield Reader(self.story, id="reader")
			yield FocusableInspector(id="inspector")

	def on_mount(self) -> None:
		if not playback_available():
			self.notify("Silent mode: no audio backend available", severity="warning")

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
		self._prefetch_next_sentence()

	def action_cursor_prev(self) -> None:
		self.reader.move_prev()
		self._sync_inspector()
		self._prefetch_next_sentence()

	def action_pronounce(self) -> None:
		sentence = self.reader.selected_sentence
		token = self.reader.selected_token
		if sentence is None or token is None:
			return
		self._pronounce(sentence, token)

	def action_read_sentence(self) -> None:
		sentence = self.reader.selected_sentence
		if sentence is None:
			return
		self._read_sentence(sentence.text)

	def _prefetch_next_sentence(self) -> None:
		index = self.reader.sentence_index + 1
		if 0 <= index < len(self.story.sentences):
			self._prefetch(self.story.sentences[index])

	@work(thread=True, exclusive=True, group="prefetch")
	def _prefetch(self, sentence: SentencePayload) -> None:
		try:
			words = dict.fromkeys(normalize(token) for token in tokenize(sentence.text))
			for word in words:
				if not word:
					continue
				cached = cache_path(
					self.settings.cache_dir, word, self.settings.piper_voice, "piper"
				)
				if cached.is_file():
					continue
				synthesize(
					word,
					model=self.settings.piper_model,
					voice=self.settings.piper_voice,
					cache_dir=self.settings.cache_dir,
				)
		except Exception:
			logger.exception("Prefetch failed for %r", sentence.text)

	@work(thread=True, exclusive=True, group="speak")
	def _pronounce(self, sentence: SentencePayload, token: str) -> None:
		inspector = self.inspector
		inspector.post_message(ShowGloss(loading=True))
		try:
			gloss = _find_gloss(sentence, token)
			if gloss is None:
				gloss = self._lookup_gloss(sentence, token)
		except Exception:
			logger.exception("Gloss lookup failed for %r", token)
			gloss = None
		if gloss is None:
			error = f"Could not gloss {token!r}. Press Enter to retry."
			self.notify(error, severity="error")
			inspector.post_message(ShowGloss(error=error))
			return
		inspector.post_message(ShowGloss(gloss))
		self._speak(normalize(token))

	@work(thread=True, exclusive=True, group="speak")
	def _read_sentence(self, text: str) -> None:
		self._speak(text)

	def _lookup_gloss(self, sentence: SentencePayload, token: str) -> WordGloss | None:
		# SQLite connections are thread-bound, so the worker opens its own.
		path = Path(self.settings.db_path).expanduser()
		path.parent.mkdir(parents=True, exist_ok=True)
		db = Database(path)
		try:
			return lookup_gloss(self.settings, db, sentence.text, token)
		finally:
			db.close()

	def _speak(self, text: str) -> None:
		try:
			path = synthesize(
				text,
				model=self.settings.piper_model,
				voice=self.settings.piper_voice,
				cache_dir=self.settings.cache_dir,
			)
		except Exception:
			logger.exception("Speech synthesis failed for %r", text)
			self.notify("Text-to-speech failed", severity="warning")
			return
		if path is None:
			self.notify("Audio unavailable", severity="warning")
			return
		try:
			result = play(path)
		except Exception:
			logger.exception("Playback failed for %s", path)
			self.notify("Playback failed", severity="warning")
			return
		if result is PlaybackResult.NO_BACKEND:
			self.notify("Silent mode: no audio backend available", severity="warning")
		elif result is PlaybackResult.FAILED:
			self.notify("Playback failed", severity="warning")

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
		return _find_gloss(sentence, token)


def main() -> None:
	TutorApp(SAMPLE_STORY, settings=load_config()).run()


if __name__ == "__main__":
	main()
