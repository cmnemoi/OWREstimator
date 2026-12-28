import json
import subprocess
from pathlib import Path

import mlflow
import pandas as pd
import pytest

from owrestimator.experiments.history import PROGRESSION, track_retrainings

REPORT = Path("models/report.json")


class Repository:
    def __init__(self, path: Path) -> None:
        self.path = path
        (path / "models").mkdir(parents=True)
        self._git("init", "--quiet")

    def retrain(self, error: float, **more: object) -> None:
        metrics = {
            "size": 100,
            "mean_absolute_error": error,
            "median_relative_error": 0.1,
        }
        report = {"model": metrics, "baseline": metrics, **more}
        (self.path / REPORT).write_text(json.dumps(report))
        self.commit(f"train a model with an error of {error}")

    def commit(self, message: str) -> None:
        self._git("add", "--all")
        self._git(
            *("-c", "user.name=Test", "-c", "user.email=test@example.com"),
            *("-c", "commit.gpgsign=false", "-c", "core.hooksPath=/dev/null"),
            *("commit", "--quiet", "--message", message),
        )

    def _git(self, *arguments: str) -> None:
        subprocess.run(["git", *arguments], cwd=self.path, check=True)


@pytest.fixture
def repository(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Repository:
    # Git sets them when a hook runs the tests, and they would win over the folder.
    for variable in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE"):
        monkeypatch.delenv(variable, raising=False)
    mlflow.set_tracking_uri(f"sqlite:///{tmp_path / 'mlflow.db'}")
    return Repository(tmp_path / "repository")


def tracked_runs() -> pd.DataFrame:
    runs = mlflow.search_runs(search_all_experiments=True)
    assert isinstance(runs, pd.DataFrame)
    return runs


def progression_of(metric: str) -> list[tuple[int, float]]:
    runs = tracked_runs()
    (run_id,) = runs[runs["tags.mlflow.runName"] == PROGRESSION]["run_id"]
    history = mlflow.MlflowClient().get_metric_history(run_id, metric)
    return [(point.step, point.value) for point in history]


def test_each_committed_retraining_is_a_run(repository: Repository) -> None:
    repository.retrain(300.0)
    repository.retrain(
        290.0,
        trained_on="2027-01-03",
        dataset={"sha256": "abc", "size": 100, "collected_on": "2027-01-02"},
        interval_coverage=0.8,
    )

    assert track_retrainings(repository.path, REPORT) == 2

    runs = tracked_runs().set_index("metrics.model_mean_absolute_error")
    retrained = runs[runs["tags.mlflow.runName"] != PROGRESSION].loc[290.0]
    assert retrained["params.trained_on"] == "2027-01-03"
    assert retrained["params.dataset_sha256"] == "abc"
    assert retrained["metrics.interval_coverage"] == 0.8
    assert retrained["metrics.baseline_mean_absolute_error"] == 290.0
    assert len(retrained["tags.commit"]) == 40
    assert "error of 290.0" in retrained["tags.mlflow.note.content"]


def test_progression_follows_the_order_of_the_retrainings(
    repository: Repository,
) -> None:
    repository.retrain(300.0)
    repository.retrain(310.0)
    repository.retrain(290.0)

    track_retrainings(repository.path, REPORT)

    assert progression_of("model_mean_absolute_error") == [
        (1, 300.0),
        (2, 310.0),
        (3, 290.0),
    ]


def test_retrainings_are_tracked_once(repository: Repository) -> None:
    repository.retrain(300.0)
    track_retrainings(repository.path, REPORT)
    (repository.path / "README.md").write_text("Not a retraining")
    repository.commit("docs: add a README")

    assert track_retrainings(repository.path, REPORT) == 0

    repository.retrain(290.0)

    assert track_retrainings(repository.path, REPORT) == 1
    assert len(tracked_runs()) == 3
    assert progression_of("model_mean_absolute_error") == [(1, 300.0), (2, 290.0)]
