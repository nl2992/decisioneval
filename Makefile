.PHONY: test lint papers
test:
	uv run pytest -q
lint:
	uv run ruff check src tests
papers:
	uv run python -I scripts/fetch_papers.py
