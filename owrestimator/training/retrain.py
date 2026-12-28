import argparse
import hashlib
import json
import logging
from dataclasses import asdict
from datetime import date
from pathlib import Path
from typing import Any

import pandas as pd
from joblib import dump

from owrestimator.collection.collection_log import CollectionLog
from owrestimator.training.dataset import build_dataset
from owrestimator.training.evaluation import (
    beats,
    cross_validated_predictions,
    measure,
    measure_by_popularity,
)
from owrestimator.training.interval import LimitInterval, cross_validated_coverage
from owrestimator.training.model import build_median_baseline, build_model

MODEL_FILE = "model.joblib"
INTERVAL_FILE = "interval.joblib"
REPORT_FILE = "report.json"
TRAINING_SET_FILE = "training_set.csv"
TRAINING_SET_COLUMNS = [
    "publication_id",
    "game",
    "category",
    "subcategory",
    "wr_time",
    "nb_of_runs",
    "runner_up_gap",
    "tas_time",
]

logger = logging.getLogger(__name__)


class BaselineNotBeaten(Exception):
    pass


def retrain(collected_path: Path, output_directory: Path, today: str) -> None:
    dataset = build_dataset(CollectionLog(collected_path).examples())
    tas_times = dataset["tas_time"]
    predictions = cross_validated_predictions(build_model, dataset)
    baseline_predictions = cross_validated_predictions(build_median_baseline, dataset)
    model_metrics = measure(tas_times, predictions)
    baseline_metrics = measure(tas_times, baseline_predictions)
    logger.info("Model: %s", model_metrics)
    logger.info("Baseline: %s", baseline_metrics)

    if not beats(model_metrics, baseline_metrics):
        raise BaselineNotBeaten(f"{model_metrics} does not beat {baseline_metrics}")

    output_directory.mkdir(parents=True, exist_ok=True)
    report = {
        "trained_on": today,
        "dataset": _describe(collected_path, dataset),
        "model": asdict(model_metrics),
        "baseline": asdict(baseline_metrics),
        "interval_coverage": cross_validated_coverage(dataset),
        "model_by_popularity": {
            label: asdict(metrics)
            for label, metrics in measure_by_popularity(dataset, predictions).items()
        },
    }
    (output_directory / REPORT_FILE).write_text(json.dumps(report, indent=2) + "\n")
    dump(build_model().fit(dataset, tas_times), output_directory / MODEL_FILE)
    dump(LimitInterval().fit(dataset, tas_times), output_directory / INTERVAL_FILE)
    # The reference that monitoring compares new TASes with.
    dataset[TRAINING_SET_COLUMNS].assign(prediction=predictions).to_csv(
        output_directory / TRAINING_SET_FILE, index=False
    )


def load_training_set(models_directory: Path) -> pd.DataFrame:
    return pd.read_csv(models_directory / TRAINING_SET_FILE)


def _describe(collected_path: Path, dataset: pd.DataFrame) -> dict[str, Any]:
    return {
        "sha256": hashlib.sha256(collected_path.read_bytes()).hexdigest(),
        "size": len(dataset),
        "collected_on": max(dataset["collected_on"].dropna(), default=None),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Train and evaluate the model.")
    parser.add_argument("--data", type=Path, default=Path("data/collected_tas.jsonl"))
    parser.add_argument("--output", type=Path, default=Path("models"))
    arguments = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    retrain(arguments.data, arguments.output, date.today().isoformat())


if __name__ == "__main__":
    main()
