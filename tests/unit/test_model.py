import numpy as np
import pandas as pd

from owrestimator.training.model import (
    build_median_baseline,
    build_model,
)


def leaderboards(size: int = 200) -> pd.DataFrame:
    generator = np.random.default_rng(0)
    return pd.DataFrame(
        {
            "wr_time": generator.uniform(60, 10_000, size),
            "released_year": generator.integers(1985, 2020, size),
            "nb_of_runs": generator.integers(1, 200, size),
        }
    )


def test_predicted_time_is_never_slower_than_the_record() -> None:
    dataset = leaderboards()
    model = build_model().fit(dataset, dataset["wr_time"] * 0.999)

    unseen = leaderboards(50) * 10

    assert (model.predict(unseen) <= unseen["wr_time"]).all()


def test_model_learns_that_popular_games_are_more_optimized() -> None:
    dataset = leaderboards()
    is_popular = dataset["nb_of_runs"] > 100
    tas_times = dataset["wr_time"] * np.where(is_popular, 0.95, 0.6)
    model = build_model().fit(dataset, tas_times)
    leaderboard = {"wr_time": 1000.0, "released_year": 2000}

    obscure, popular = model.predict(
        pd.DataFrame(
            [leaderboard | {"nb_of_runs": 5}, leaderboard | {"nb_of_runs": 180}]
        )
    )

    assert obscure < 700 < 900 < popular


def test_baseline_applies_the_median_improvement_to_every_record() -> None:
    dataset = pd.DataFrame(
        {"wr_time": [100.0, 100.0, 100.0], "released_year": 2000, "nb_of_runs": 1}
    )
    baseline = build_median_baseline().fit(dataset, pd.Series([50.0, 80.0, 90.0]))

    assert baseline.predict(dataset).tolist() == [80.0, 80.0, 80.0]
