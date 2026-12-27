from typing import Optional

from owrestimator.collection.collect import (
    Game,
    TrainingExample,
    WorldRecord,
    collect_training_example,
)
from owrestimator.collection.leaderboard_matching import Leaderboard
from owrestimator.collection.tas_publication import TasPublication

WARPLESS = Leaderboard("any", "Any%", "Warpless", {"warps": "no"})
WITH_WARPS = Leaderboard("any", "Any%", "Warps", {"warps": "yes"})
BUBBLE_BOBBLE = Game("bb", "Bubble Bobble", 1986, [WARPLESS, WITH_WARPS])
TWO_DIFFICULTIES = Game(
    "bb",
    "Bubble Bobble",
    1986,
    [Leaderboard("any", "Any%", label, {}) for label in ("Easy", "Normal")],
)
WARPLESS_RECORD = WorldRecord(
    time=1800.0,
    nb_of_runs=2,
    run_times=[1800.0, 1850.0],
    run_dates=["2020-01-01", None],
    weblink="https://run",
)


def collect(
    goal: str = "warpless",
    game: Optional[Game] = BUBBLE_BOBBLE,
    world_record: Optional[WorldRecord] = WARPLESS_RECORD,
) -> TrainingExample:
    return collect_training_example(
        TasPublication(64, "Bubble Bobble", goal, "NES", 1638.4, "2004-04-19"),
        find_game=lambda name, system: game,
        get_world_record=lambda game, leaderboard: (
            world_record if leaderboard == WARPLESS else None
        ),
    )


def test_tas_is_compared_with_the_record_of_its_own_subcategory() -> None:
    assert collect() == TrainingExample(
        publication_id=64,
        game="Bubble Bobble",
        goal="warpless",
        tas_time=1638.4,
        category="Any%",
        subcategory="Warpless",
        released_year=1986,
        wr_time=1800.0,
        nb_of_runs=2,
        run_times=[1800.0, 1850.0],
        run_dates=["2020-01-01", None],
        system="NES",
        published_on="2004-04-19",
    )


def test_rejections_keep_their_reason() -> None:
    assert collect(game=None).rejection == "unknown_game"
    assert collect(goal="pacifist").rejection == "unknown_goal"
    assert collect(goal="Any%", game=TWO_DIFFICULTIES).rejection == "ambiguous_goal"
    assert collect(world_record=None).rejection == "no_run"
