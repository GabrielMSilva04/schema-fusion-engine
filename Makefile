.PHONY: help install dev-install up down restart logs check test lint format clean

help: ## Show this help message
	@echo "SchemaFusion Engine - Makefile Commands"
	@echo ""
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-20s\033[0m %s\n", $$1, $$2}'

install: ## Install production dependencies
	pip install -r requirements.txt

dev-install: ## Install development dependencies
	pip install -r requirements.txt
	pip install -e ".[dev]"

up: ## Start Docker infrastructure
	docker compose -f docker/docker-compose.yml up -d

down: ## Stop Docker infrastructure
	docker compose -f docker/docker-compose.yml down

restart: ## Restart Docker infrastructure
	docker compose -f docker/docker-compose.yml restart

logs: ## Show Docker logs
	docker compose -f docker/docker-compose.yml logs -f

check: ## Verify Trino connectivity and catalogs
	python scripts/check_fusion.py

test: ## Run tests
	pytest tests/

lint: ## Run linters
	ruff check src/ scripts/
	mypy src/

format: ## Format code
	black src/ scripts/
	ruff check --fix src/ scripts/

clean: ## Clean Python cache and build artifacts
	find . -type d -name __pycache__ -exec rm -r {} +
	find . -type f -name "*.pyc" -delete
	find . -type d -name "*.egg-info" -exec rm -r {} +
	rm -rf build/ dist/ .pytest_cache/ .mypy_cache/ .ruff_cache/

run-api: ## Run FastAPI development server
	uvicorn src.main:app --reload --host 0.0.0.0 --port 8000

run-cli: ## Run CLI check command
	python -m src.cli check

