import argparse
import json
import logging
from dataclasses import asdict
from datetime import date
from enum import Enum
from pathlib import Path

import pandas as pd
from joblib import load

from owrestimator.collection.collection_log import CollectionLog
from owrestimator.monitoring.drift import Status
from owrestimator.monitoring.monitor import (
    NOTHING_TO_MONITOR,
    MonitoringReport,
    examples_since_training,
    monitor,
)
from owrestimator.training.dataset import build_leaderboards
from owrestimator.training.evaluation import Metrics, measure
from owrestimator.training.retrain import (
    MODEL_FILE,
    TRAINING_SET_FILE,
    BaselineNotBeaten,
    load_training_set,
    retrain,
)

HISTORY_FILE = "monitoring_history.jsonl"
# About 150 records fell and 100 TASes were published in 2026, so every 6 weeks.
MIN_CHANGES_TO_RETRAIN = 30


class Retraining(str, Enum):
    NOT_NEEDED = "not_needed"
    ACCEPTED = "accepted"
    REJECTED = "rejected"


def run_pipeline(collected_path: Path, models_directory: Path, today: str) -> str:
    """Monitor the deployed model, retrain it if needed, and summarize it all."""
    leaderboards = build_leaderboards(CollectionLog(collected_path).examples())
    is_first_model = not (models_directory / MODEL_FILE).exists()
    report = (
        NOTHING_TO_MONITOR
        if is_first_model
        else _monitor_deployed_model(models_directory, leaderboards)
    )
    new_ids = _new_publication_ids(models_directory, leaderboards)

    retraining = Retraining.NOT_NEEDED
    if is_first_model or report.nb_of_changes >= MIN_CHANGES_TO_RETRAIN:
        retraining = _retrain(collected_path, models_directory, today)

    new_model_performance = (
        _performance_on(new_ids, models_directory)
        if retraining == Retraining.ACCEPTED and report.nb_of_new_tases > 0
        else None
    )
    _append_to_history(models_directory, today, report, retraining)
    return _summarize(report, retraining, new_model_performance)


def _monitor_deployed_model(
    models_directory: Path, leaderboards: pd.DataFrame
) -> MonitoringReport:
    training_set = load_training_set(models_directory)
    model = load(models_directory / MODEL_FILE)
    return monitor(model, training_set, leaderboards)


def _new_publication_ids(
    models_directory: Path, leaderboards: pd.DataFrame
) -> pd.Series:
    if not (models_directory / TRAINING_SET_FILE).exists():
        return leaderboards["publication_id"]
    return examples_since_training(leaderboards, load_training_set(models_directory))[
        "publication_id"
    ]


def _retrain(collected_path: Path, models_directory: Path, today: str) -> Retraining:
    try:
        retrain(collected_path, models_directory, today)
    except BaselineNotBeaten:
        return Retraining.REJECTED
    return Retraining.ACCEPTED


def _performance_on(publication_ids: pd.Series, models_directory: Path) -> Metrics:
    """Cross-validated, thus comparable with a model that never saw these TASes."""
    training_set = load_training_set(models_directory)
    rows = training_set[training_set["publication_id"].isin(publication_ids)]
    return measure(rows["tas_time"], rows["prediction"])


def _append_to_history(
    models_directory: Path,
    today: str,
    report: MonitoringReport,
    retraining: Retraining,
) -> None:
    models_directory.mkdir(parents=True, exist_ok=True)
    entry = {"date": today, **asdict(report), "retraining": retraining}
    with (models_directory / HISTORY_FILE).open("a", encoding="utf-8") as file:
        file.write(json.dumps(entry) + "\n")


def _summarize(
    report: MonitoringReport,
    retraining: Retraining,
    new_model_performance: Metrics | None,
) -> str:
    decision = {
        Retraining.NOT_NEEDED: (
            f"No retraining: fewer than {MIN_CHANGES_TO_RETRAIN} new TASes or records."
        ),
        Retraining.ACCEPTED: "New model trained: it beats the baseline.",
        Retraining.REJECTED: "New model rejected: it does not beat the baseline.",
    }[retraining]
    lines = [
        f"**{decision}**",
        "",
        f"- New TASes since the last training: {report.nb_of_new_tases}",
        (
            f"- Improved world records: {report.nb_of_improved_records}, "
            f"of which {report.nb_of_beaten_predictions} beat the predicted limit"
        ),
        f"- Drifts: {_summarize_drifts(report)}",
        "",
    ]
    performances = {
        "Deployed model": report.performance,
        "New model": new_model_performance,
    }
    rows = [
        f"| {name} | {metrics.median_relative_error:.1%} "
        f"| {metrics.mean_absolute_error:.0f} s |"
        for name, metrics in performances.items()
        if metrics is not None
    ]
    if rows:
        lines += [
            f"On the {report.nb_of_new_tases} new TASes, before learning from them:",
            "",
            "| | Median relative error | Mean absolute error |",
            "|---|---|---|",
            *rows,
        ]
    return "\n".join(lines).strip() + "\n"


def _summarize_drifts(report: MonitoringReport) -> str:
    drifted = [drift.name for drift in report.drifts if drift.status == Status.DRIFT]
    unknown = [
        drift.name for drift in report.drifts if drift.status == Status.NOT_ENOUGH_DATA
    ]
    summary = ", ".join(drifted) or "none detected"
    return summary + (f" (not enough data: {', '.join(unknown)})" if unknown else "")


def main() -> None:
    parser = argparse.ArgumentParser(description="Monitor and retrain the model.")
    parser.add_argument("--data", type=Path, default=Path("data/collected_tas.jsonl"))
    parser.add_argument("--models", type=Path, default=Path("models"))
    arguments = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    print(run_pipeline(arguments.data, arguments.models, date.today().isoformat()))


if __name__ == "__main__":
    main()
