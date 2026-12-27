import pytest

from owrestimator.collection.collect import TrainingExample
from owrestimator.training.dataset import InvalidDataset, build_dataset

ACCEPTED = TrainingExample(
    publication_id=64,
    game="Bubble Bobble",
    goal="warpless",
    tas_time=1638.4,
    category="Any%",
    subcategory="Warpless",
    released_year=1986,
    wr_time=1800.0,
    nb_of_runs=12,
)


def with_changes(**changes) -> TrainingExample:
    return TrainingExample(**(ACCEPTED.__dict__ | changes))


def test_dataset_holds_accepted_examples_only() -> None:
    rejected = TrainingExample(65, "Unknown", "", 10.0, rejection="unknown_game")

    dataset = build_dataset([ACCEPTED, rejected])

    assert dataset["publication_id"].tolist() == [64]


def test_tas_slower_than_the_record_is_not_a_best_possible_time() -> None:
    slower_tas = with_changes(publication_id=65, game="Contra", tas_time=2000.0)

    assert build_dataset([ACCEPTED, slower_tas])["publication_id"].tolist() == [64]


def test_only_the_fastest_tas_of_a_leaderboard_is_kept() -> None:
    faster = with_changes(publication_id=65, tas_time=1600.0)

    assert build_dataset([ACCEPTED, faster])["publication_id"].tolist() == [65]


@pytest.mark.parametrize(
    "corruption",
    [
        {"wr_time": None},
        {"tas_time": 0.0},
        {"released_year": 0},
        {"nb_of_runs": 0},
    ],
)
def test_corrupted_values_are_refused(corruption: dict) -> None:
    with pytest.raises(InvalidDataset):
        build_dataset([ACCEPTED, with_changes(game="Contra", **corruption)])


def test_empty_dataset_is_refused() -> None:
    with pytest.raises(InvalidDataset):
        build_dataset([])
