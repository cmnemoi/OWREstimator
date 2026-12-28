"""Compare candidate models on the same data, and keep a trace of each of them."""

import argparse
import hashlib
import os
import subprocess
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pandas as pd

os.environ.setdefault("MLFLOW_DISABLE_TELEMETRY", "true")
import mlflow

from owrestimator.collection.collection_log import CollectionLog
from owrestimator.experiments.candidates import CANDIDATES, DEPLOYED
from owrestimator.training.dataset import build_dataset
from owrestimator.training.evaluation import cross_validated_predictions, measure
from owrestimator.training.model import ImprovementRegressor

EXPERIMENT = "best-possible-time"
LOCAL_STORE = "sqlite:///mlflow.db"
ERRORS = ["mean_absolute_error", "median_relative_error"]

BuildModel = Callable[[], ImprovementRegressor]


def compare(
    collected_path: Path, candidates: dict[str, BuildModel], nb_of_repeats: int
) -> pd.DataFrame:
    """Repeat the cross-validation, since one split can favour a model by luck."""
    dataset = build_dataset(CollectionLog(collected_path).examples())
    context = {
        "dataset_sha256": hashlib.sha256(collected_path.read_bytes()).hexdigest(),
        "dataset_size": len(dataset),
        "nb_of_repeats": nb_of_repeats,
    }
    errors = {
        name: _repeated_errors(build_model, dataset, nb_of_repeats)
        for name, build_model in candidates.items()
    }

    mlflow.set_experiment(EXPERIMENT)
    summary = {}
    for name, build_model in candidates.items():
        metrics = _summarize(errors[name], errors[DEPLOYED])
        with mlflow.start_run(run_name=name):
            mlflow.set_tag("code_version", _code_version())
            mlflow.log_params(context | _describe(build_model()))
            mlflow.log_metrics(metrics)
        summary[name] = metrics
    return pd.DataFrame(summary).T


def _repeated_errors(
    build_model: BuildModel, dataset: pd.DataFrame, nb_of_repeats: int
) -> pd.DataFrame:
    repeats = [
        cross_validated_predictions(build_model, dataset, seed=seed)
        for seed in range(nb_of_repeats)
    ]
    errors = pd.DataFrame(
        measure(dataset["tas_time"], predictions) for predictions in repeats
    )[ERRORS]
    return errors.assign(
        slower_than_record=[
            (predictions > dataset["wr_time"]).mean() for predictions in repeats
        ]
    )


def _summarize(errors: pd.DataFrame, deployed: pd.DataFrame) -> dict[str, float]:
    means = errors.mean()
    wins = (errors[ERRORS] < deployed[ERRORS]).mean().add_prefix("wins_on_")
    return {str(name): float(value) for name, value in (*means.items(), *wins.items())}


def _describe(model: ImprovementRegressor) -> dict[str, Any]:

    regressor = model.share_regressor
    return {
        "features": ", ".join(model.get_features()),
        "regressor": type(regressor).__name__,
        "model": type(model).__name__,
        **regressor.get_params(),
    }


def _code_version() -> str:
    return subprocess.run(
        ["git", "describe", "--always", "--dirty"],
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()


def main() -> None:
    parser = argparse.ArgumentParser(description="Compare candidate models.")
    parser.add_argument("--data", type=Path, default=Path("data/collected_tas.jsonl"))
    parser.add_argument("--repeats", type=int, default=8)
    arguments = parser.parse_args()
    if "MLFLOW_TRACKING_URI" not in os.environ:
        mlflow.set_tracking_uri(LOCAL_STORE)
    print(compare(arguments.data, CANDIDATES, arguments.repeats).round(4).to_string())


if __name__ == "__main__":
    main()
