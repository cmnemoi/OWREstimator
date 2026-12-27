import numpy as np
import pandas as pd
import pytest

from owrestimator.monitoring.drift import Status, measure_drift, measure_error_drift
from owrestimator.monitoring.monitor import examples_since_training, monitor

GENERATOR = np.random.default_rng(0)


def examples(size: int, first_id: int = 0, nb_of_runs: int = 50) -> pd.DataFrame:
    wr_times = GENERATOR.uniform(100, 5000, size)
    return pd.DataFrame(
        {
            "publication_id": range(first_id, first_id + size),
            "wr_time": wr_times,
            "released_year": GENERATOR.integers(1985, 2005, size),
            "nb_of_runs": GENERATOR.integers(1, nb_of_runs, size),
            "tas_time": wr_times * GENERATOR.uniform(0.8, 0.9, size),
        }
    )


class ModelPredicting:
    def __init__(self, share_of_record: float) -> None:
        self._share_of_record = share_of_record

    def predict(self, leaderboards: pd.DataFrame) -> pd.Series:
        return leaderboards["wr_time"] * self._share_of_record


def training_set() -> pd.DataFrame:
    dataset = examples(300)
    return dataset.assign(prediction=dataset["wr_time"] * 0.85)


def test_same_distribution_is_stable() -> None:
    reference = pd.Series(GENERATOR.normal(0, 1, 500))
    current = pd.Series(GENERATOR.normal(0, 1, 200))

    assert measure_drift("x", reference, current).status == Status.STABLE


def test_shifted_distribution_has_drifted() -> None:
    reference = pd.Series(GENERATOR.normal(0, 1, 500))
    current = pd.Series(GENERATOR.normal(1, 1, 200))

    assert measure_drift("x", reference, current).status == Status.DRIFT


def test_too_few_examples_do_not_raise_an_alert() -> None:
    reference = pd.Series(GENERATOR.normal(0, 1, 500))
    current = pd.Series(GENERATOR.normal(5, 1, 29))

    assert measure_drift("x", reference, current).status == Status.NOT_ENOUGH_DATA


def test_significant_but_tiny_shift_is_stable() -> None:
    reference = pd.Series(GENERATOR.normal(0, 1, 50_000))
    current = pd.Series(GENERATOR.normal(0.05, 1, 50_000))

    drift = measure_drift("x", reference, current)

    assert drift.p_value is not None and drift.p_value < 0.01
    assert drift.status == Status.STABLE


def test_only_larger_errors_are_a_concept_drift() -> None:
    reference = pd.Series(GENERATOR.uniform(0, 0.1, 300))

    assert measure_error_drift(reference, reference[:100] * 3).status == Status.DRIFT
    assert measure_error_drift(reference, reference[:100] / 3).status == Status.STABLE


def test_only_unseen_tases_are_monitored() -> None:
    dataset = examples(10)

    unseen = examples_since_training(dataset, training_set=dataset[:8])

    assert unseen["publication_id"].tolist() == [8, 9]


def test_model_still_right_on_new_tases_has_no_concept_drift() -> None:
    report = monitor(ModelPredicting(0.85), training_set(), examples(100, 1000))

    assert report.nb_of_new_examples == 100
    assert report.performance is not None
    assert report.performance.median_relative_error == pytest.approx(0.03, abs=0.02)
    assert report.drift_of("error").status == Status.STABLE


def test_model_now_wrong_on_new_tases_has_a_concept_drift() -> None:
    report = monitor(ModelPredicting(0.5), training_set(), examples(100, 1000))

    assert report.drift_of("error").status == Status.DRIFT


def test_data_drift_is_located_on_its_feature() -> None:
    popular_games = examples(100, 1000, nb_of_runs=5000)

    report = monitor(ModelPredicting(0.85), training_set(), popular_games)

    assert report.drift_of("nb_of_runs").status == Status.DRIFT
    assert report.drift_of("wr_time").status == Status.STABLE


def test_monitoring_without_new_tas() -> None:
    report = monitor(ModelPredicting(0.85), training_set(), examples(0))

    assert report.performance is None
    assert {drift.status for drift in report.drifts} == {Status.NOT_ENOUGH_DATA}
