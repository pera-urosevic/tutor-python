import runpy
import tomllib
from pathlib import Path
from unittest.mock import patch

from textual.binding import Binding
from textual.widgets import Static

from app.main import SAMPLE_STORY, TutorApp
from app.schemas import SentencePayload, StoryPayload, WordGloss
from app.widgets.inspector import IDLE_TEXT, Inspector
from app.widgets.reader import Reader


def make_story() -> StoryPayload:
	return StoryPayload(
		title="Saludos",
		target_lang="es",
		native_lang="en",
		sentences=[
			SentencePayload(
				text="uno hola mundo",
				glosses=[
					WordGloss(
						surface="hola", lemma="hola", translation="hello", pos="interjection"
					),
				],
			),
		],
	)


async def test_mounts_reader_and_inspector() -> None:
	app = TutorApp(SAMPLE_STORY)
	async with app.run_test():
		assert len(app.query(Reader)) == 1
		assert len(app.query(Inspector)) == 1


def test_bindings_are_keyboard_only() -> None:
	keys = {
		binding.key if isinstance(binding, Binding) else binding[0] for binding in TutorApp.BINDINGS
	}
	assert {"q", "tab", "left", "right", "n", "p"} <= keys
	assert all(not key.startswith(("mouse", "click")) for key in keys)


async def test_arrow_keys_move_reader_cursor() -> None:
	app = TutorApp(SAMPLE_STORY)
	async with app.run_test() as pilot:
		reader = app.query_one(Reader)
		assert reader.cursor == (0, 0)
		await pilot.press("right")
		assert reader.cursor == (0, 1)
		await pilot.press("left")
		assert reader.cursor == (0, 0)


async def test_n_and_p_move_reader_cursor() -> None:
	app = TutorApp(SAMPLE_STORY)
	async with app.run_test() as pilot:
		reader = app.query_one(Reader)
		await pilot.press("n")
		assert reader.cursor == (0, 1)
		await pilot.press("n")
		assert reader.cursor == (0, 2)
		await pilot.press("p")
		assert reader.cursor == (0, 1)


async def test_tab_focuses_inspector() -> None:
	app = TutorApp(SAMPLE_STORY)
	async with app.run_test() as pilot:
		inspector = app.query_one(Inspector)
		await pilot.press("tab")
		await pilot.pause()
		assert app.focused is inspector


async def test_sample_story_renders_on_mount() -> None:
	app = TutorApp(SAMPLE_STORY)
	async with app.run_test():
		reader = app.query_one(Reader)
		rendered = [str(line.content) for line in reader.query(Static)]
		assert rendered == [sentence.text for sentence in SAMPLE_STORY.sentences]


async def test_selection_change_updates_inspector() -> None:
	app = TutorApp(make_story())
	async with app.run_test() as pilot:
		inspector = app.query_one(Inspector)
		await pilot.press("right")
		await pilot.pause()
		assert "hello" in str(inspector.content)
		await pilot.press("right")
		await pilot.pause()
		assert IDLE_TEXT in str(inspector.content)


def test_main_module_calls_main() -> None:
	with patch("app.main.main") as main:
		runpy.run_module("app.__main__", run_name="__main__")
	main.assert_called_once_with()


def test_tutor_script_is_declared() -> None:
	pyproject_path = Path(__file__).resolve().parents[1] / "pyproject.toml"
	pyproject = tomllib.loads(pyproject_path.read_text(encoding="utf-8"))
	assert pyproject["project"]["scripts"]["tutor"] == "app.main:main"
