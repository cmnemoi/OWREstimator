from typing import Optional

from owrestimator.app.back import TASPrediction, predict_tas_time
from owrestimator.collection.collect import Game, WorldRecord
from owrestimator.collection.leaderboard_matching import Leaderboard

SEEDED = Leaderboard("warpless", "Any% Warpless", "Seeded", {"seed": "yes"})
UNSEEDED = Leaderboard("warpless", "Any% Warpless", "Unseeded", {"seed": "no"})
DEAD_CELLS = Game("dc", "Dead Cells", 2017, [SEEDED, UNSEEDED])
RECORDS = {
    "yes": WorldRecord(97.303, 1, [97.303], [None], "https://seeded"),
}


def predict(leaderboard: Leaderboard) -> Optional[TASPrediction]:
    return predict_tas_time(
        DEAD_CELLS,
        leaderboard,
        get_world_record=lambda game_id, category_id, variables: (
            RECORDS.get(variables["seed"])
        ),
        predict_tas_time_from_wr=lambda game, world_record: world_record.time - 7.303,
    )


def test_prediction_is_based_on_the_record_of_the_chosen_subcategory() -> None:
    assert predict(SEEDED) == TASPrediction(
        predicted_time="0:01:30",
        WR_link="https://seeded",
        WR_time="0:01:37.303000",
    )


def test_leaderboard_without_run_has_no_prediction() -> None:
    assert predict(UNSEEDED) is None
