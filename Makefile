# Enterprise AI Assistant — Makefile
# Common development tasks

.PHONY: help dev backend frontend install test clean docker-dev docker-prod

help: ## Show this help
	@echo "Enterprise AI Assistant — Available commands:"
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | \
		awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-15s\033[0m %s\n", $$1, $$2}'

## Development

install: ## Install all dependencies (backend + frontend)
	cd backend && pip install -r requirements.txt
	cd frontend && npm install

dev: ## Start both backend and frontend (requires tmux or two terminals)
	@echo "Starting backend on http://localhost:8000"
	@echo "Starting frontend on http://localhost:5173"
	@echo ""
	@echo "Open two terminals and run:"
	@echo "  Terminal 1: make backend"
	@echo "  Terminal 2: make frontend"

backend: ## Start backend dev server
	cd backend && uvicorn main:app --reload --host 0.0.0.0 --port 8000

frontend: ## Start frontend dev server
	cd frontend && npm run dev

## Database

migrate: ## Run database migrations
	cd backend && alembic upgrade head

migrate-create: ## Create a new migration (usage: make migrate-create MSG="add users table")
	cd backend && alembic revision --autogenerate -m "$(MSG)"

init-db: ## Initialize database tables
	cd backend && python -m database.init_db

## Testing

test: ## Run backend tests
	cd backend && pytest -v

## Docker

docker-dev: ## Start development environment with Docker
	docker compose -f docker/docker-compose.dev.yml up

docker-prod: ## Build and start production environment with Docker
	docker compose -f docker/docker-compose.yml up --build

## Cleanup

clean: ## Remove generated files
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete 2>/dev/null || true
	rm -rf frontend/node_modules 2>/dev/null || true
	rm -rf backend/data 2>/dev/null || true
	@echo "Cleaned up generated files."
