all: setup-git-hooks install check test 

check: check-format check-lint

check-format:
	uv run ruff format . --diff

check-lint:
	uv run ruff check .

install:
	uv lock --locked
	uv sync --locked --group dev --group lint --group test

lint:
	uv run ruff format .
	uv run ruff check . --fix

setup-git-hooks:
	chmod +x hooks/pre-commit
	chmod +x hooks/pre-push
	git config core.hooksPath hooks

test:
	uv run pytest -v -n auto --dist loadfile --cov=owrestimator --cov-report=xml

collect:
	uv run python -m owrestimator.collection

backtest:
	uv run python -m owrestimator.monitoring.backtest

experiments:
	uv run --group experiments python -m owrestimator.experiments.compare

experiments-ui:
	MLFLOW_DISABLE_TELEMETRY=true uv run --group experiments mlflow ui --backend-store-uri sqlite:///mlflow.db

pipeline:
	uv run python -m owrestimator.pipeline

retrain:
	uv run python -m owrestimator.training.retrain

.PHONY: all backtest check check-format check-lint collect experiments experiments-ui install lint pipeline retrain test setup-git-hooks
