from dataclasses import asdict

import pandas as pd

from owrestimator.collection.collect import TrainingExample

FIRST_VIDEO_GAME_YEAR = 1950
LEADERBOARD_KEY = ["game", "category", "subcategory"]


class InvalidDataset(Exception):
    pass


def build_dataset(examples: list[TrainingExample]) -> pd.DataFrame:
    return keep_best_possible_times(build_leaderboards(examples))


def build_leaderboards(examples: list[TrainingExample]) -> pd.DataFrame:
    accepted = [asdict(example) for example in examples if example.rejection is None]
    if not accepted:
        raise InvalidDataset("The dataset has no accepted example")

    dataset = pd.DataFrame(accepted).drop(columns="rejection")
    _refuse_corrupted_values(dataset)
    return dataset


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
