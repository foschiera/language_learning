.PHONY: help setup setup-backend setup-frontend \
	lint lint-backend lint-frontend \
	format format-backend format-frontend \
	typecheck typecheck-backend typecheck-frontend \
	arch-check \
	test test-unit test-integration test-frontend \
	check clean

SHELL := /usr/bin/env bash

help: ## Mostra os alvos disponíveis
	@awk 'BEGIN {FS = ":.*##"; printf "\nUso:\n  make \033[36m<target>\033[0m\n\nAlvos:\n"} /^[a-zA-Z0-9_-]+:.*?##/ { printf "  \033[36m%-20s\033[0m %s\n", $$1, $$2 }' $(MAKEFILE_LIST)

# ------------------------------------------------------------------------------
# Setup
# ------------------------------------------------------------------------------
setup: setup-backend setup-frontend ## Instala dependências de dev do backend e frontend

setup-backend: ## Sincroniza ambiente Python (uv) com dependências de dev
	cd backend && uv sync --group dev

setup-frontend: ## Instala dependências Node do frontend
	cd frontend && npm install

# ------------------------------------------------------------------------------
# Lint & Format
# ------------------------------------------------------------------------------
lint: lint-backend lint-frontend ## Executa linters do backend e frontend

lint-backend: ## Executa Ruff check e verificação de formatação no backend
	cd backend && uv run ruff check . && uv run ruff format --check .

lint-frontend: ## Executa ESLint e Prettier check no frontend
	cd frontend && npm run lint && npm run format:check

format: format-backend format-frontend ## Formata código do backend e frontend

format-backend: ## Aplica correções automáticas e formatação Ruff no backend
	cd backend && uv run ruff check --fix . && uv run ruff format .

format-frontend: ## Formata código do frontend com Prettier e ESLint --fix
	cd frontend && npm run format && npm run lint:fix

# ------------------------------------------------------------------------------
# Typecheck & Architecture
# ------------------------------------------------------------------------------
typecheck: typecheck-backend typecheck-frontend ## Verifica tipagem estática (mypy --strict + tsc)

typecheck-backend: ## Executa mypy --strict no backend
	cd backend && uv run mypy --strict src tests

typecheck-frontend: ## Executa tsc --noEmit no frontend
	cd frontend && npm run typecheck

arch-check: ## Valida fronteiras hexagonais e pureza de domínio (ADR-002 / RNF04)
	cd backend && uv run lint-imports

# ------------------------------------------------------------------------------
# Tests
# ------------------------------------------------------------------------------
test: test-unit test-frontend ## Executa testes rápidos (unitários backend + frontend)

test-unit: ## Executa testes unitários do backend com cobertura
	cd backend && uv run pytest -m unit

test-integration: ## Executa testes de integração do backend (PostgreSQL + pgvector via Testcontainers)
	cd backend && uv run pytest -m integration -v

test-frontend: ## Executa testes do frontend com Vitest
	cd frontend && npm run test

# ------------------------------------------------------------------------------
# Full Quality Gate (espelha o CI)
# ------------------------------------------------------------------------------
check: lint typecheck arch-check test ## Executa toda a suíte de qualidade local (espelho do CI)

clean: ## Remove caches temporários de ferramentas de qualidade
	rm -rf backend/.mypy_cache backend/.ruff_cache backend/.pytest_cache backend/htmlcov backend/.coverage backend/coverage.xml
	rm -rf frontend/dist frontend/coverage
