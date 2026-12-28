import argparse
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Optional

import pandas as pd

from owrestimator.collection.collect import TrainingExample
from owrestimator.collection.collection_log import CollectionLog
from owrestimator.monitoring.drift import MIN_EXAMPLES
from owrestimator.training.dataset import (
    build_leaderboards,
    keep_best_possible_times,
    runner_up_gap,
)
from owrestimator.training.evaluation import cross_validated_predictions, measure
from owrestimator.training.model import build_model


@dataclass(frozen=True)
class BacktestResult:
    as_of: str
    nb_of_leaderboards: int
    nb_of_improved_records: int
    nb_of_beaten_predictions: int
    median_relative_error: float


def runs_as_of(
    run_times: list[float], run_dates: list[Optional[str]], day: str
) -> list[float]:
    """The times of the leaderboard that day, as far as we know.

    A leaderboard only keeps the best run of each player, so a record later
    beaten by its own holder is missing.
    """
    return sorted(
        time
        for time, date in zip(run_times, run_dates)
        if date is not None and date <= day
    )


def backtest(examples: list[TrainingExample], as_of: str) -> Optional[BacktestResult]:
    """Predict limits as we would have that day, then see what happened since."""
    past = _leaderboards_as_of(examples, as_of)
    if len(past) < MIN_EXAMPLES:
        return None
    predictions = cross_validated_predictions(build_model, past)
    return BacktestResult(
        as_of=as_of,
        nb_of_leaderboards=len(past),
        nb_of_improved_records=int((past["wr_time_now"] < past["wr_time"]).sum()),
        nb_of_beaten_predictions=int((past["wr_time_now"] < predictions).sum()),
        median_relative_error=measure(
            past["tas_time"], predictions
        ).median_relative_error,
    )


def _leaderboards_as_of(examples: list[TrainingExample], day: str) -> pd.DataFrame:
    published = [
        example
        for example in examples
        if example.rejection is None
        and example.run_times
        and example.run_dates
        and (example.published_on or "") <= day
    ]
    if not published:
        return pd.DataFrame()
    leaderboards = build_leaderboards(published)
    past_runs = [
        runs_as_of(times, dates, day)
        for times, dates in zip(leaderboards["run_times"], leaderboards["run_dates"])
    ]
    past = leaderboards.assign(
        wr_time_now=leaderboards["wr_time"],
        wr_time=[runs[0] if runs else None for runs in past_runs],
        nb_of_runs=[len(runs) for runs in past_runs],
        runner_up_gap=[runner_up_gap(runs) for runs in past_runs],
    )
    return keep_best_possible_times(past.dropna(subset=["wr_time"]))


def main() -> None:
    parser = argparse.ArgumentParser(description="Replay the model in the past.")
    parser.add_argument("--data", type=Path, default=Path("data/collected_tas.jsonl"))
    parser.add_argument("--from-year", type=int, default=2016)
    parser.add_argument("--to-year", type=int, default=2026)
    arguments = parser.parse_args()

    examples = CollectionLog(arguments.data).examples()
    results = [
        backtest(examples, f"{year}-01-01")
        for year in range(arguments.from_year, arguments.to_year + 1)
    ]
    table = pd.DataFrame(asdict(result) for result in results if result is not None)
    print("Not enough data" if table.empty else table.round(3).to_string(index=False))


if __name__ == "__main__":
    main()
