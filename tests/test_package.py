import app
import app.widgets


def test_app_package_imports() -> None:
	assert app.__name__ == "app"


def test_widgets_package_imports() -> None:
	assert app.widgets.__name__ == "app.widgets"
