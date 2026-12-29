import pandas as pd
import pytest

from owrestimator.training.evaluation import (
    Metrics,
    beats,
    cross_validated_predictions,
    measure,
    measure_by_popularity,
    popularity_of,
)


class RememberGames:
    """Fails if asked about a game already seen during training."""

    def fit(self, dataset: pd.DataFrame, tas_times: pd.Series) -> RememberGames:
        self._games = set(dataset["game"])
        return self

    def predict(self, dataset: pd.DataFrame) -> pd.Series:
        assert self._games.isdisjoint(dataset["game"])
        return dataset["wr_time"]


def test_a_game_is_never_in_both_training_and_validation_data() -> None:
    dataset = pd.DataFrame(
        {
            "game": [f"game {i // 3}" for i in range(60)],
            "wr_time": [float(i) for i in range(60)],
            "tas_time": 1.0,
        }
    )

    predictions = cross_validated_predictions(RememberGames, dataset)

    assert predictions.tolist() == dataset["wr_time"].tolist()


def test_metrics_measure_absolute_and_relative_errors() -> None:
    metrics = measure(
        pd.Series([100.0, 200.0, 100.0]), pd.Series([110.0, 200.0, 150.0])
    )

    assert metrics == Metrics(
        size=3,
        mean_absolute_error=20.0,
        median_relative_error=pytest.approx(0.1),
    )


def test_metrics_are_measured_by_popularity() -> None:
    dataset = pd.DataFrame({"nb_of_runs": [1, 3, 500], "tas_time": [10.0, 10.0, 10.0]})

    metrics = measure_by_popularity(dataset, pd.Series([12.0, 12.0, 10.0]))

    assert metrics["1-3 runs"].mean_absolute_error == 2.0
    assert metrics["20+ runs"].mean_absolute_error == 0.0
    assert "4-7 runs" not in metrics


def test_a_model_must_improve_every_metric_to_beat_the_baseline() -> None:
    baseline = Metrics(10, mean_absolute_error=100.0, median_relative_error=0.1)

    assert beats(Metrics(10, 90.0, 0.09), baseline)
    assert not beats(Metrics(10, 90.0, 0.11), baseline)
    assert not beats(Metrics(10, 110.0, 0.09), baseline)


def test_seeds_split_the_games_differently() -> None:
    dataset = pd.DataFrame(
        {
            "game": [f"game {i}" for i in range(50)],
            "wr_time": 1.0,
            "tas_time": [float(i) for i in range(50)],
        }
    )

    class MeanOfTraining:
        def fit(self, dataset: pd.DataFrame, tas_times: pd.Series) -> MeanOfTraining:
            self._mean = tas_times.mean()
            return self

        def predict(self, dataset: pd.DataFrame) -> list[float]:
            return [self._mean] * len(dataset)

    first, same, other = (
        cross_validated_predictions(MeanOfTraining, dataset, seed=seed).tolist()
        for seed in (1, 1, 2)
    )

    assert first == same
    assert first != other


def test_popularity_of_a_leaderboard() -> None:
    assert [popularity_of(n) for n in (1, 3, 4, 19, 20, 5000)] == [
        "1-3 runs",
        "1-3 runs",
        "4-7 runs",
        "8-19 runs",
        "20+ runs",
        "20+ runs",
    ]
