.PHONY: help install dev test test-cov test-watch lint format check clean run build docs

# Default target
help:
	@echo "winnow - Fast Linux photo viewer for culling"
	@echo ""
	@echo "Available targets:"
	@echo "  make install     - Install dependencies"
	@echo "  make dev         - Install with dev dependencies"
	@echo "  make test        - Run tests"
	@echo "  make test-cov    - Run tests with coverage report"
	@echo "  make test-watch  - Run tests in watch mode"
	@echo "  make lint        - Run ruff linter"
	@echo "  make format      - Format code with ruff"
	@echo "  make check       - Run all checks (lint + test)"
	@echo "  make clean       - Remove cache and build artifacts"
	@echo "  make run         - Run the application (pass DIR=/path/to/photos)"
	@echo "  make build       - Build the package"
	@echo ""

# Installation
install:
	uv sync

dev:
	uv sync --all-extras

# Testing
test:
	uv run pytest

test-cov:
	uv run pytest --cov --cov-report=html --cov-report=term

test-watch:
	uv run pytest-watch

# Code quality
lint:
	uv run ruff check src tests

format:
	uv run ruff format src tests
	uv run ruff check --select I --fix src tests

check: lint test

# Cleanup
clean:
	rm -rf .pytest_cache
	rm -rf .ruff_cache
	rm -rf .coverage
	rm -rf htmlcov
	rm -rf dist
	rm -rf build
	rm -rf src/*.egg-info
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete

# Running
run:
ifdef DIR
	uv run winnow $(DIR)
else
	@echo "Usage: make run DIR=/path/to/photos"
	@echo "Example: make run DIR=~/Pictures/2024-vacation"
endif

# Building
build:
	uv build

# Development utilities
repl:
	uv run python

shell:
	uv run python -i -c "from winnow.core import *; from winnow.app import *"
