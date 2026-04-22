.PHONY: dev dev-frontend test verify seed

dev:  ## Start backend on port 8000
	uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

dev-frontend:  ## Start frontend on port 5173 (proxies /api to :8000)
	cd frontend && npm run dev

test:  ## Run pytest suite
	pytest

verify: test  ## Run tests (alias for CI)
	@echo "All checks passed"

seed:  ## Populate the SQLite DB with sample posts and matchups
	python -m seed.seed
