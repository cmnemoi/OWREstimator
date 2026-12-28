import numpy as np
import pandas as pd

from owrestimator.training.interval import (
    CONFIDENCE,
    LimitInterval,
    cross_validated_coverage,
)


def dataset(size: int = 400) -> tuple[pd.DataFrame, pd.Series]:
    """Obscure leaderboards are far less predictable than popular ones."""
    generator = np.random.default_rng(0)
    nb_of_runs = generator.integers(1, 200, size)
    spread = np.where(nb_of_runs > 100, 0.02, 0.3)
    leaderboards = pd.DataFrame(
        {
            "game": [f"game {id}" for id in range(size)],
            "wr_time": generator.uniform(60, 10_000, size),
            "nb_of_runs": nb_of_runs,
            "runner_up_gap": generator.uniform(0, 1, size),
        }
    )
    shares = 0.95 - generator.uniform(0, 1, size) * spread
    return leaderboards, leaderboards["wr_time"] * shares


def test_interval_never_exceeds_the_record() -> None:
    leaderboards, tas_times = dataset()

    interval = LimitInterval().fit(leaderboards, tas_times).predict(leaderboards)

    assert (interval["fastest"] <= interval["slowest"]).all()
    assert (interval["slowest"] <= leaderboards["wr_time"]).all()


def test_interval_is_wider_when_leaderboards_are_less_predictable() -> None:
    leaderboards, tas_times = dataset()

    interval = LimitInterval().fit(leaderboards, tas_times).predict(leaderboards)

    width = (interval["slowest"] - interval["fastest"]) / leaderboards["wr_time"]
    is_popular = leaderboards["nb_of_runs"] > 100
    assert width[~is_popular].mean() > 3 * width[is_popular].mean()


def test_interval_holds_as_many_unseen_tases_as_promised() -> None:
    leaderboards, tas_times = dataset()

    coverage = cross_validated_coverage(leaderboards.assign(tas_time=tas_times))

    assert abs(coverage - CONFIDENCE) < 0.06
