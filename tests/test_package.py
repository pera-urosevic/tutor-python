import backend


def test_backend_package_imports() -> None:
	assert backend.__name__ == "backend"
