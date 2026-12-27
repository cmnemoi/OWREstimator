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
            "game": [f"game {id}" for id in range(first_id, first_id + size)],
            "category": "Any%",
            "subcategory": "",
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


def test_only_unseen_tases_are_new() -> None:
    leaderboards = examples(10)

    unseen = examples_since_training(leaderboards, training_set=leaderboards[:8])

    assert unseen["publication_id"].tolist() == [8, 9]


def test_model_still_right_on_new_tases_has_no_concept_drift() -> None:
    report = monitor(ModelPredicting(0.85), training_set(), examples(100, 1000))

    assert report.nb_of_new_tases == 100
    assert report.performance is not None
    assert report.performance.median_relative_error == pytest.approx(0.03, abs=0.02)
    assert report.drift_of("error").status == Status.STABLE


def test_model_now_wrong_on_new_tases_has_a_concept_drift() -> None:
    report = monitor(ModelPredicting(0.5), training_set(), examples(100, 1000))

    assert report.drift_of("error").status == Status.DRIFT


def test_data_drift_is_located_on_its_feature() -> None:
    training = training_set()
    more_popular = training.assign(nb_of_runs=training["nb_of_runs"] * 10)

    report = monitor(ModelPredicting(0.85), training, more_popular)

    assert report.drift_of("nb_of_runs").status == Status.DRIFT
    assert report.drift_of("wr_time").status == Status.STABLE


def test_nothing_new() -> None:
    training = training_set()

    report = monitor(ModelPredicting(0.85), training, training)

    assert report.nb_of_changes == 0
    assert report.nb_of_beaten_predictions == 0
    assert report.performance is None
    assert report.drift_of("error").status == Status.NOT_ENOUGH_DATA


def test_records_falling_close_to_the_tas_are_a_target_drift() -> None:
    training = training_set()
    better_records = training.assign(wr_time=training["tas_time"] * 1.01)

    report = monitor(ModelPredicting(0.85), training, better_records)

    assert report.nb_of_improved_records == 300
    assert report.drift_of("tas_share").status == Status.DRIFT


def test_a_record_under_the_predicted_limit_proves_the_model_wrong() -> None:
    training = training_set()
    records = training["wr_time"].copy()
    records.iloc[0] = training["prediction"].iloc[0] - 1
    records.iloc[1] = training["prediction"].iloc[1] + 1

    report = monitor(ModelPredicting(0.85), training, training.assign(wr_time=records))

    assert report.nb_of_improved_records == 2
    assert report.nb_of_beaten_predictions == 1


def test_a_record_faster_than_the_tas_is_still_monitored() -> None:
    training = training_set()
    records = training["wr_time"].copy()
    records.iloc[0] = training["tas_time"].iloc[0] / 2

    report = monitor(ModelPredicting(0.85), training, training.assign(wr_time=records))

    assert report.nb_of_beaten_predictions == 1
