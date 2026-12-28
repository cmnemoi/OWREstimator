from pathlib import Path

import mlflow
import pandas as pd
import pytest

from owrestimator.experiments.candidates import CANDIDATES, DEPLOYED
from owrestimator.experiments.compare import compare
from tests.integration.test_pipeline import World


@pytest.fixture
def runs(tmp_path: Path) -> pd.DataFrame:
    World(tmp_path).publish(100)
    mlflow.set_tracking_uri(f"sqlite:///{tmp_path / 'mlflow.db'}")
    compared = {
        name: CANDIDATES[name]
        for name in (DEPLOYED, "median_baseline", "linear", "predict_the_time")
    }

    compare(tmp_path / "data/collected_tas.jsonl", compared, nb_of_repeats=2)

    runs = mlflow.search_runs(search_all_experiments=True)
    assert isinstance(runs, pd.DataFrame)
    return runs.set_index("tags.mlflow.runName")


def test_every_candidate_is_tracked_with_its_errors(runs: pd.DataFrame) -> None:
    assert set(runs.index) == {
        DEPLOYED,
        "median_baseline",
        "linear",
        "predict_the_time",
    }
    errors = runs["metrics.mean_absolute_error"]
    assert errors[DEPLOYED] < errors["median_baseline"]


def test_a_run_can_be_reproduced(runs: pd.DataFrame) -> None:
    run = runs.loc[DEPLOYED]

    assert run["params.features"] == "wr_time, nb_of_runs, runner_up_gap"
    assert run["params.regressor"] == "GradientBoostingRegressor"
    assert run["params.max_depth"] == "2"
    assert run["params.dataset_size"] == "100"
    assert len(run["params.dataset_sha256"]) == 64
    assert run["tags.code_version"]


def test_a_candidate_is_compared_with_the_deployed_model(runs: pd.DataFrame) -> None:
    wins = runs["metrics.wins_on_mean_absolute_error"]

    assert wins["median_baseline"] == 0
    assert wins[DEPLOYED] == 0


def test_only_predicting_a_share_guarantees_a_limit_faster_than_the_record(
    runs: pd.DataFrame,
) -> None:
    slower = runs["metrics.slower_than_record"]

    assert slower[DEPLOYED] == 0
    assert slower["predict_the_time"] > 0
