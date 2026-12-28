"""Show in MLflow how the deployed model has progressed.

Git is the source: each retraining commits its report, wherever it ran.
"""

import argparse
import json
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import mlflow
from mlflow.entities import Metric, Param, RunTag

from owrestimator.experiments.tracking import use_local_store_by_default

EXPERIMENT = "retrainings"
PROGRESSION = "progression"


@dataclass(frozen=True)
class Retraining:
    commit: str
    committed_at: int
    message: str
    report: dict[str, Any]

    @property
    def name(self) -> str:
        return f"{self.report.get('trained_on', 'undated')} {self.commit[:7]}"

    @property
    def params(self) -> dict[str, str]:
        """The first reports have neither date nor description of the data."""
        dataset = self.report.get("dataset", {})
        params = {f"dataset_{name}": str(value) for name, value in dataset.items()}
        if "trained_on" in self.report:
            params["trained_on"] = self.report["trained_on"]
        return params

    @property
    def metrics(self) -> dict[str, float]:
        metrics = {
            f"{predictor}_{name}": float(value)
            for predictor in ("model", "baseline")
            for name, value in self.report[predictor].items()
        }
        if "interval_coverage" in self.report:
            metrics["interval_coverage"] = self.report["interval_coverage"]
        return metrics


def track_retrainings(repository: Path, report_path: Path) -> int:
    """Add the retrainings MLflow does not know yet, and return their number."""
    experiment_id = mlflow.set_experiment(EXPERIMENT).experiment_id
    client = mlflow.MlflowClient()
    runs = client.search_runs([experiment_id], max_results=1000)
    tracked_commits = {run.data.tags.get("commit") for run in runs}
    progression_ids = [
        run.info.run_id for run in runs if run.info.run_name == PROGRESSION
    ]
    new_retrainings = [
        (step, retraining)
        for step, retraining in enumerate(_retrainings(repository, report_path), 1)
        if retraining.commit not in tracked_commits
    ]
    if not new_retrainings:
        return 0

    progression_id = (
        progression_ids[0]
        if progression_ids
        else client.create_run(experiment_id, run_name=PROGRESSION).info.run_id
    )
    for step, retraining in new_retrainings:
        metrics = [
            Metric(name, value, retraining.committed_at, step)
            for name, value in retraining.metrics.items()
        ]
        client.log_batch(progression_id, metrics=metrics)
        _track(client, experiment_id, retraining, metrics)
    client.set_terminated(progression_id)
    return len(new_retrainings)


def _track(
    client: mlflow.MlflowClient,
    experiment_id: str,
    retraining: Retraining,
    metrics: list[Metric],
) -> None:
    run = client.create_run(
        experiment_id, start_time=retraining.committed_at, run_name=retraining.name
    )
    client.log_batch(
        run.info.run_id,
        metrics=metrics,
        params=[Param(name, value) for name, value in retraining.params.items()],
        tags=[
            RunTag("commit", retraining.commit),
            RunTag("mlflow.note.content", retraining.message),
        ],
    )
    client.set_terminated(run.info.run_id, end_time=retraining.committed_at)


def _retrainings(repository: Path, report_path: Path) -> list[Retraining]:
    """From the oldest to the newest."""
    log = _git(
        repository,
        *("log", "--reverse", "--diff-filter=AM", "--format=%H %ct %s"),
        *("--", report_path.as_posix()),
    )
    retrainings = []
    for line in log.splitlines():
        commit, seconds, message = line.split(" ", 2)
        report = _git(repository, "show", f"{commit}:{report_path.as_posix()}")
        retrainings.append(
            Retraining(commit, int(seconds) * 1000, message, json.loads(report))
        )
    return retrainings


def _git(repository: Path, *arguments: str) -> str:
    return subprocess.run(
        ["git", *arguments], cwd=repository, capture_output=True, text=True, check=True
    ).stdout


def main() -> None:
    argparse.ArgumentParser(description=__doc__).parse_args()
    use_local_store_by_default()
    nb_of_retrainings = track_retrainings(Path.cwd(), Path("models/report.json"))
    print(f"{nb_of_retrainings} new retrainings tracked")


if __name__ == "__main__":
    main()
