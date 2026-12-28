from dataclasses import asdict

import pandas as pd

from owrestimator.collection.collect import TrainingExample
from owrestimator.collection.leaderboard_matching import uses_game_breaking_glitch

FIRST_VIDEO_GAME_YEAR = 1950
NO_RUNNER_UP = -1.0
LEADERBOARD_KEY = ["game", "category", "subcategory"]


class InvalidDataset(Exception):
    pass


def build_dataset(examples: list[TrainingExample]) -> pd.DataFrame:
    return keep_best_possible_times(build_leaderboards(examples))


def build_leaderboards(examples: list[TrainingExample]) -> pd.DataFrame:
    accepted = [asdict(example) for example in examples if _is_comparable(example)]
    if not accepted:
        raise InvalidDataset("The dataset has no accepted example")

    dataset = pd.DataFrame(accepted).drop(columns="rejection")
    _refuse_corrupted_values(dataset)
    return dataset.assign(
        runner_up_gap=[runner_up_gap(times or []) for times in dataset["run_times"]]
    )


def runner_up_gap(run_times: list[float]) -> float:
    """How far the second run is from the record: a small gap means a fought record."""
    if len(run_times) < 2:
        return NO_RUNNER_UP
    record, runner_up = sorted(run_times)[:2]
    return (runner_up - record) / record


def keep_best_possible_times(dataset: pd.DataFrame) -> pd.DataFrame:
    """A TAS that humans have beaten does not tell the best possible time."""
    is_best_possible_time = dataset["tas_time"] < dataset["wr_time"]
    return (
        dataset[is_best_possible_time]
        .sort_values("tas_time")
        .drop_duplicates(LEADERBOARD_KEY)
        .sort_values("publication_id")
        .reset_index(drop=True)
    )


def _is_comparable(example: TrainingExample) -> bool:
    """Runners may ban the glitches which end the game at once, and TASes do not."""
    return example.rejection is None and not uses_game_breaking_glitch(example.goal)


def _refuse_corrupted_values(dataset: pd.DataFrame) -> None:
    is_valid = (
        (dataset["tas_time"] > 0)
        & (dataset["wr_time"] > 0)
        & (dataset["nb_of_runs"] > 0)
        & (dataset["released_year"] > FIRST_VIDEO_GAME_YEAR)
    )
    if not is_valid.all():
        invalid_ids = dataset.loc[~is_valid, "publication_id"].tolist()
        raise InvalidDataset(f"Corrupted values in publications {invalid_ids}")
