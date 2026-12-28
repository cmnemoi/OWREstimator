from pathlib import Path

import pytest

from owrestimator.collection.polite_client import PoliteClient
from owrestimator.collection.speedrun_com import (
    BASE_URL,
    SECONDS_BETWEEN_REQUESTS,
    SpeedrunCom,
)


@pytest.fixture
def speedrun_com(tmp_path: Path) -> SpeedrunCom:
    return SpeedrunCom(
        PoliteClient(BASE_URL, SECONDS_BETWEEN_REQUESTS, "OWREstimator-tests", tmp_path)
    )


def test_dead_cells_records_differ_between_subcategories(
    speedrun_com: SpeedrunCom,
) -> None:
    game = speedrun_com.find_game("Dead Cells", "PC")
    assert game is not None
    seeded, unseeded = [
        leaderboard
        for leaderboard in game.leaderboards
        if leaderboard.category == "Any% Warpless"
    ]

    seeded_record = speedrun_com.get_world_record(
        game.id, seeded.category_id, seeded.variables, game.timing
    )
    unseeded_record = speedrun_com.get_world_record(
        game.id, unseeded.category_id, unseeded.variables, game.timing
    )

    assert seeded_record is not None and unseeded_record is not None
    assert seeded_record.time != unseeded_record.time


def test_game_with_only_a_similar_name_is_unknown(speedrun_com: SpeedrunCom) -> None:
    assert speedrun_com.find_game("Dead Cell", "PC") is None


def test_furi_record_is_the_one_shown_on_the_site(speedrun_com: SpeedrunCom) -> None:
    game = speedrun_com.find_game("Furi", "PC")
    assert game is not None
    leaderboard = next(
        board
        for board in game.leaderboards
        if board.name == "Speedrun Mode - Legacy Rider No Skip"
    )

    record = speedrun_com.get_world_record(
        game.id, leaderboard.category_id, leaderboard.variables, game.timing
    )

    assert record is not None and record.time <= 1621
