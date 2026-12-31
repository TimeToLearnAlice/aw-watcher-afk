.PHONY: build test package clean

build:
	poetry install

test:
	poetry run aw-watcher-afk --help  # Ensures that it at least starts
	poetry run python -m unittest discover -s tests -p "test_afk_*.py"
	poetry run python -m unittest discover -s tests -p "test_windows_input_diagnostic.py"
	make typecheck
	poetry run python -u try/drive.py

typecheck:
	poetry run mypy aw_watcher_afk --ignore-missing-imports

package:
	pyinstaller aw-watcher-afk.spec --clean --noconfirm
	cp -r try-out dist/aw-watcher-afk/ || true

clean:
	rm -rf build dist
	rm -rf aw_watcher_afk/__pycache__
