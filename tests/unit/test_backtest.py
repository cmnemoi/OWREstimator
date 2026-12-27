import numpy as np

from owrestimator.collection.collect import TrainingExample
from owrestimator.monitoring.backtest import backtest, record_as_of


def test_past_record_only_counts_the_runs_of_that_time() -> None:
    run_times = [90.0, 95.0, 100.0, 110.0]
    run_dates = ["2026-01-01", None, "2023-05-01", "2020-01-01"]

    assert record_as_of(run_times, run_dates, "2024-01-01") == (100.0, 2)
    assert record_as_of(run_times, run_dates, "2021-01-01") == (110.0, 1)
    assert record_as_of(run_times, run_dates, "2019-01-01") is None


def history(final_share: float) -> list[TrainingExample]:
    """Records of 1.25 times the TAS in 2020, then of `final_share` times in 2025."""
    tas_times = np.random.default_rng(0).uniform(100, 5000, 100)
    return [
        TrainingExample(
            publication_id=id,
            game=f"game {id}",
            goal="",
            tas_time=tas_time,
            category="Any%",
            subcategory="",
            released_year=1990,
            wr_time=tas_time * final_share,
            nb_of_runs=2,
            published_on="2010-01-01" if id < 80 else "2024-01-01",
            run_times=[tas_time * final_share, tas_time * 1.25],
            run_dates=["2025-01-01", "2020-01-01"],
        )
        for id, tas_time in enumerate(tas_times)
    ]


def test_backtest_only_learns_from_tases_published_at_that_time() -> None:
    result = backtest(history(final_share=1.1), "2022-01-01")

    assert result is not None
    assert result.nb_of_leaderboards == 80


def test_backtest_counts_predictions_beaten_since() -> None:
    held = backtest(history(final_share=1.1), "2022-01-01")
    beaten = backtest(history(final_share=0.9), "2022-01-01")

    assert held is not None and beaten is not None
    assert (held.nb_of_improved_records, held.nb_of_beaten_predictions) == (80, 0)
    assert (beaten.nb_of_improved_records, beaten.nb_of_beaten_predictions) == (80, 80)


def test_backtest_needs_enough_leaderboards() -> None:
    assert backtest(history(final_share=1.1)[:20], "2022-01-01") is None
