PNPM := $(shell command -v pnpm 2>/dev/null || echo /home/jaysu/.local/node/bin/pnpm)
SKIP_AUDIT ?= 0

.PHONY: install check format test run

install:
	cd backend && uv sync
	cd frontend && $(PNPM) install

check:
	cd backend && uv run ruff check . && uv run ruff format --check . && uv run mypy src tests && uv run pytest
	cd frontend && $(PNPM) lint && $(PNPM) typecheck && $(PNPM) test
	./scripts/secret_scan.sh history
	./scripts/check_handoff.sh
	@if [ "$(SKIP_AUDIT)" != "1" ]; then \
		(cd backend && uv run pip-audit); \
		(cd frontend && $(PNPM) audit --prod); \
	else \
		echo "SKIP_AUDIT=1: skipped pip-audit and pnpm audit"; \
	fi

format:
	cd backend && uv run ruff format .
	cd frontend && $(PNPM) format

test:
	cd backend && uv run pytest
	cd frontend && $(PNPM) test

run:
	@echo "Start backend: cd backend && uv run uvicorn twiggy.main:app --reload"
	@echo "Start frontend: cd frontend && pnpm dev"
