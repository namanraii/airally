.PHONY: setup dev test lint e2e build

setup:
	cd backend && uv sync --group dev
	cd frontend && npm ci

dev:
	cd backend && uv run uvicorn airally.main:app --reload --host 127.0.0.1 --port 8000

test:
	cd backend && uv run pytest
	cd frontend && npm test

lint:
	cd backend && uv run ruff check src tests && uv run ruff format --check src tests && uv run mypy src
	cd frontend && npx tsc --noEmit && npx eslint src

build:
	docker build -t airally:local .

e2e:
	cd frontend && npx playwright test
