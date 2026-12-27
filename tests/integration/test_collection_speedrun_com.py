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
        PoliteClient(
            BASE_URL, SECONDS_BETWEEN_REQUESTS, "OWREstimator-scraper", tmp_path
        )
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
        game.id, seeded.category_id, seeded.variables
    )
    unseeded_record = speedrun_com.get_world_record(
        game.id, unseeded.category_id, unseeded.variables
    )

    assert seeded_record is not None and unseeded_record is not None
    assert seeded_record.time != unseeded_record.time


def test_game_with_only_a_similar_name_is_unknown(speedrun_com: SpeedrunCom) -> None:
    assert speedrun_com.find_game("Dead Cell", "PC") is None
