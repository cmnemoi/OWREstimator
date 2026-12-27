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
	uv run pytest -v --cov=owrestimator --cov-report=xml

train:
	uv run python owrestimator/training/train.py

collect:
	uv run python -m owrestimator.collection

backtest:
	uv run python -m owrestimator.monitoring.backtest

pipeline:
	uv run python -m owrestimator.pipeline

retrain:
	uv run python -m owrestimator.training.retrain

.PHONY: all backtest check check-format check-lint collect install lint pipeline retrain test train setup-git-hooks
