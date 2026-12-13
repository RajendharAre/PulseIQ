.PHONY: help install data train api web test test-all bench docker-up clean

PY ?= python3
export PYTHONPATH := src

help:           ## Show available targets
	@grep -E '^[a-zA-Z_-]+:.*?## ' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  %-12s %s\n", $$1, $$2}'

install:        ## Install Python and Node dependencies
	$(PY) -m pip install -r requirements-dev.txt
	cd frontend && npm ci

data:           ## Download the WDBC dataset (UCI, with offline fallback)
	$(PY) scripts/download_dataset.py

train:          ## Train, calibrate, threshold and evaluate the model (~1 minute)
	$(PY) -m pulseiq.train

api:            ## Run the FastAPI backend on :8000
	$(PY) -m uvicorn pulseiq.api.main:app --reload --port 8000

web:            ## Run the React dashboard on :5173 (proxies /api to :8000)
	cd frontend && npm run dev

test:           ## Fast test suite (no retraining)
	$(PY) -m pytest

test-all:       ## Include the end-to-end retraining test (~1 minute)
	$(PY) -m pytest -m "slow or not slow"
	cd frontend && npm test

bench:          ## Load test a running API (start `make api` first)
	$(PY) scripts/benchmark.py --requests 500 --concurrency 16

docker-up:      ## Build and run the full stack with Docker
	docker compose up --build

clean:          ## Remove caches and local runtime data
	find . -name __pycache__ -type d -prune -exec rm -rf {} +
	rm -rf .pytest_cache frontend/dist data/pulseiq.db
