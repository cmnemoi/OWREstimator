import pytest

from owrestimator.app.back import (
    Reliability,
    TASPrediction,
    format_time,
    predict_tas_time,
    rate_reliability,
)
from owrestimator.app.ml import BestTime
from owrestimator.collection.collect import Game, WorldRecord
from owrestimator.collection.leaderboard_matching import Leaderboard

SEEDED = Leaderboard("warpless", "Any% Warpless", "Seeded", {"seed": "yes"})
UNSEEDED = Leaderboard("warpless", "Any% Warpless", "Unseeded", {"seed": "no"})
DEAD_CELLS = Game("dc", "Dead Cells", 2017, [SEEDED, UNSEEDED], timing="ingame")
RECORDS = {
    "yes": WorldRecord(97.303, 1, [97.303], [None], "https://seeded"),
}


def predict(leaderboard: Leaderboard) -> TASPrediction | None:
    return predict_tas_time(
        DEAD_CELLS,
        leaderboard,
        get_world_record=lambda game_id, category_id, variables, timing: (
            RECORDS.get(variables["seed"]) if timing == "ingame" else None
        ),
        predict_tas_time_from_wr=lambda world_record: BestTime(
            world_record.time - 7.303, fastest=80.0, slowest=95.0, typical_error=0.144
        ),
    )


def test_prediction_is_based_on_the_record_of_the_chosen_subcategory() -> None:
    assert predict(SEEDED) == TASPrediction(
        predicted_time="1:30.000",
        fastest_time="1:20.000",
        slowest_time="1:35.000",
        WR_link="https://seeded",
        WR_time="1:37.303",
        reliability=Reliability.UNKNOWN,
        typical_error=0.144,
        nb_of_runs=1,
    )


def test_leaderboard_without_run_has_no_prediction() -> None:
    assert predict(UNSEEDED) is None


@pytest.mark.parametrize(
    "typical_error, reliability",
    [
        (0.045, Reliability.GOOD),
        (0.088, Reliability.FAIR),
        (0.144, Reliability.LOW),
    ],
)
def test_reliability_depends_on_the_errors_made_on_similar_leaderboards(
    typical_error: float, reliability: Reliability
) -> None:
    assert rate_reliability(typical_error, timing="realtime") == reliability


def test_reliability_is_unknown_for_games_the_model_never_learned_from() -> None:
    assert rate_reliability(0.045, timing="ingame") == Reliability.UNKNOWN


@pytest.mark.parametrize(
    "seconds, text",
    [
        (5.5, "5.500"),
        (97.303, "1:37.303"),
        (213.491, "3:33.491"),
        (3605.0, "1:00:05.000"),
        (90000.0, "25:00:00.000"),
        (59.9999, "1:00.000"),
    ],
)
def test_times_read_as_on_a_leaderboard(seconds: float, text: str) -> None:
    assert format_time(seconds) == text
