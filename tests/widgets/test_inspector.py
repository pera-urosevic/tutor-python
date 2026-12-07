from textual.app import App, ComposeResult

from app.schemas import WordGloss
from app.widgets.inspector import (
	LOADING_TEXT,
	PRONUNCIATION_PLACEHOLDER,
	Inspector,
	ShowGloss,
)


def make_gloss(pronunciation: str | None = "ˈɡa.tos") -> WordGloss:
	return WordGloss(
		surface="gatos",
		lemma="gato",
		translation="cats",
		pos="noun",
		pronunciation=pronunciation,
	)


class InspectorHost(App[None]):
	def compose(self) -> ComposeResult:
		yield Inspector()


def rendered(inspector: Inspector) -> str:
	return str(inspector.content)


async def test_show_gloss_carries_gloss_loading_flag_and_error() -> None:
	app = InspectorHost()
	async with app.run_test():
		gloss = make_gloss()
		message = ShowGloss(gloss)
		assert message.gloss is gloss
		assert message.loading is False
		assert message.error is None

		state = ShowGloss(gloss, loading=True, error="boom")
		assert state.gloss is gloss
		assert state.loading is True
		assert state.error == "boom"


async def test_renders_every_gloss_field() -> None:
	app = InspectorHost()
	async with app.run_test() as pilot:
		inspector = app.query_one(Inspector)
		inspector.post_message(ShowGloss(make_gloss()))
		await pilot.pause()
		text = rendered(inspector)
		assert "gatos → cats" in text
		assert "gato · noun" in text
		assert "ˈɡa.tos" in text


async def test_missing_pronunciation_renders_placeholder() -> None:
	app = InspectorHost()
	async with app.run_test() as pilot:
		inspector = app.query_one(Inspector)
		inspector.post_message(ShowGloss(make_gloss(pronunciation=None)))
		await pilot.pause()
		assert PRONUNCIATION_PLACEHOLDER in rendered(inspector)


async def test_loading_state_renders() -> None:
	app = InspectorHost()
	async with app.run_test() as pilot:
		inspector = app.query_one(Inspector)
		inspector.post_message(ShowGloss(loading=True))
		await pilot.pause()
		assert LOADING_TEXT in rendered(inspector)


async def test_error_state_renders() -> None:
	app = InspectorHost()
	async with app.run_test() as pilot:
		inspector = app.query_one(Inspector)
		inspector.post_message(ShowGloss(error="lookup failed"))
		await pilot.pause()
		text = rendered(inspector)
		assert "Error" in text
		assert "lookup failed" in text
