# make help - one-word commands for the whole suite (Linux, macOS, WSL; on Windows use the commands inside)
CODE = src tests scripts agents mlops orchestration docs/architecture
.PHONY: help install dev lint format test check fixtures up down smoke load k8s-validate rules register pipeline-plan pipeline monitor agent site reports diagram clean

help:            ## list the commands
	@grep -E '^[a-z-]+:.*##' $(MAKEFILE_LIST) | awk 'BEGIN {FS=":.*## "}; {printf "  \033[33m%-15s\033[0m %s\n", $$1, $$2}'

install:         ## runtime and test dependencies (editable src/ install)
	python -m pip install -e .
	python -m pip install -r requirements.txt

dev:             ## developer tools, operations layer and git hooks
	pip install -r requirements-dev.txt -r requirements-ops.txt && pre-commit install

lint:            ## black, isort, flake8, ruff, mypy, bandit (as CI)
	black --check $(CODE)
	isort --check-only $(CODE)
	flake8 $(CODE)
	ruff check $(CODE)
	mypy
	bandit -q -c pyproject.toml -r src/ agents/ mlops/ orchestration/ scripts/

format:          ## auto-format the code
	black $(CODE)
	isort $(CODE)

test:            ## the full test suite
	pytest

check: lint test ## everything CI runs on Python code
	python scripts/check_notebook_syntax.py
	python scripts/build_site.py --check

fixtures:        ## SYNTHETIC CI fixtures for BP1-BP4 (only where the real gitignored artifacts are absent)
	python scripts/make_ci_fixtures.py

up:              ## all 8 services + Prometheus (9090) + Alertmanager (9093) + Grafana (3000)
	git lfs pull
	docker compose up -d --build

down:            ## stop the local stack
	docker compose down

smoke:           ## smoke-test every local service (C360_API_KEY must be set)
	for s in bp1:8001 bp2:8002 bp3:8003 bp4:8004 bp5:8005 bp6:8006 bp7:8007 activation:8010; do \
	  python scripts/smoke_test.py --service $${s%%:*} --url http://127.0.0.1:$${s##*:} --key $$C360_API_KEY || exit 1; done

load:            ## k6 load test of BP7 (SERVICE/PORT to change): 200 requests/s for 60 s, p95 must stay under 50 ms
	docker run --rm -i --network host -e SERVICE=$${SERVICE:-bp7} -e BASE_URL=http://127.0.0.1:$${PORT:-8007} \
	  -e API_KEY=$$C360_API_KEY grafana/k6:1.8.3 run - < loadtest/service_load.js

k8s-validate:    ## render and validate the Kubernetes manifests
	for o in staging production; do kubectl kustomize deploy/k8s/overlays/$$o | kubeconform -strict -summary -kubernetes-version 1.31.0 -; done

rules:           ## alert rules: syntax + unit tests, Alertmanager config
	promtool check rules deploy/observability/alerts.yml
	cd deploy/observability && promtool test rules alerts_test.yml
	amtool check-config deploy/observability/alertmanager/alertmanager.yml

register:        ## register the BP1-BP3 champions in MLflow (alias follows the governance tier)
	python mlops/register_model.py

pipeline-plan:   ## show the gate-notebook run order (Prefect flow)
	python orchestration/pipeline_flow.py --plan

pipeline:        ## run every gate notebook in dependency order (needs data/raw/)
	python orchestration/pipeline_flow.py

monitor:         ## schedule the monthly gate-6 monitoring notebooks with Prefect - keeps running
	python orchestration/pipeline_flow.py --serve-monitoring

agent:           ## start the MCP server for AI agents (stdio)
	python agents/mcp_server.py

site:            ## refresh the website pages and the README results from the saved results
	python scripts/build_site.py

reports:         ## report pack (every unit + roll-up, all formats), governance pack, site, consistency check
	python scripts/build_report_pack.py
	python scripts/build_governance.py
	python scripts/build_site.py
	python scripts/check_report_consistency.py

diagram:         ## regenerate the architecture SVG and 3200-px PNG
	python docs/architecture/build_architecture.py

clean:           ## remove local run outputs and caches
	rm -rf orchestration/runs mlops/mlruns mlops/mlflow.db .pytest_cache .mypy_cache .ruff_cache
	find . -type d -name "__pycache__" -not -path "./data/*" -exec rm -rf {} +
