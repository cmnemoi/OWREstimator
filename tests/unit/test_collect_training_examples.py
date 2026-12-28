from dataclasses import replace

import pytest

from owrestimator.collection.collect import (
    Game,
    TrainingExample,
    WorldRecord,
    collect_training_example,
    needs_refresh,
    refresh_world_record,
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
    game: Game | None = BUBBLE_BOBBLE,
    world_record: WorldRecord | None = WARPLESS_RECORD,
) -> TrainingExample:
    return collect_training_example(
        TasPublication(64, "Bubble Bobble", goal, "NES", 1638.4, "2004-04-19"),
        today="2027-01-01",
        find_game=lambda name, system: game,
        get_world_record=lambda game_id, category_id, variables, timing: (
            world_record if variables == WARPLESS.variables else None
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
        game_id="bb",
        category_id="any",
        variables={"warps": "no"},
        collected_on="2027-01-01",
    )


def test_rejections_keep_their_reason() -> None:
    assert collect(game=None).rejection == "unknown_game"
    assert collect(goal="pacifist").rejection == "unknown_goal"
    assert collect(goal="Any%", game=TWO_DIFFICULTIES).rejection == "ambiguous_goal"
    assert collect(world_record=None).rejection == "no_run"


def test_tas_is_not_compared_with_runs_timed_in_game() -> None:
    timed_in_game = replace(BUBBLE_BOBBLE, timing="ingame")

    assert collect(game=timed_in_game).rejection == "other_timing"


def test_tas_is_not_compared_with_a_game_of_the_same_name_on_other_platforms() -> None:
    """Spider-Man 2 on DS is not the game of the GameCube."""
    game = replace(BUBBLE_BOBBLE, platforms=("GameCube",))

    assert collect(game=game).rejection == "other_platform"
    assert collect(goal="pacifist", game=game).rejection == "other_platform"


def test_refresh_only_updates_the_record_of_the_same_leaderboard() -> None:
    asked = []
    faster_record = WorldRecord(1700.0, 1, [1700.0], ["2027-01-20"], "https://run")

    def get_world_record(
        game_id: str, category_id: str, variables: dict[str, str], timing: str
    ):
        asked.append((game_id, category_id, variables))
        return faster_record

    refreshed = refresh_world_record(collect(), "2027-02-01", get_world_record)

    assert asked == [("bb", "any", {"warps": "no"})]
    assert (refreshed.wr_time, refreshed.nb_of_runs) == (1700.0, 1)
    assert refreshed.run_dates == ["2027-01-20"]
    assert refreshed.tas_time == 1638.4
    assert refreshed.collected_on == "2027-02-01"


def test_refresh_keeps_the_known_record_of_a_leaderboard_that_disappeared() -> None:
    refreshed = refresh_world_record(collect(), "2027-02-01", lambda *_: None)

    assert refreshed.wr_time == 1800.0


@pytest.mark.parametrize(
    "changes, is_needed",
    [
        ({}, True),
        ({"collected_on": "2026-12-25"}, False),
        ({"rejection": "unknown_goal"}, False),
        ({"game_id": None}, False),
        ({"tas_time": 2000.0}, False),
    ],
)
def test_only_old_records_above_their_tas_are_refreshed(
    changes: dict, is_needed: bool
) -> None:
    example = TrainingExample(
        publication_id=1,
        game="Contra",
        goal="",
        tas_time=600.0,
        wr_time=700.0,
        game_id="contra",
        collected_on="2026-12-01",
    )

    assert needs_refresh(replace(example, **changes), "2026-12-20") == is_needed
