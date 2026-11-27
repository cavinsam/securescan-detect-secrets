.PHONY: up down migrate seed test lint test-backend test-frontend lint-backend lint-frontend

up:
	docker compose -f infra/docker-compose.yml up -d

down:
	docker compose -f infra/docker-compose.yml down

migrate:
	cd backend && alembic upgrade head

seed:
	cd backend && python -m app.cli.seed_cli

test-backend:
	cd backend && pytest

test-frontend:
	cd frontend && npm test -- --run

test: test-backend test-frontend

lint-backend:
	cd backend && ruff check . && ruff format --check . && mypy app/engine app/providers app/evidence app/risk

lint-frontend:
	cd frontend && npm run lint

lint: lint-backend lint-frontend
