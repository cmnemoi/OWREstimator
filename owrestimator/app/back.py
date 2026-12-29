from dataclasses import dataclass
from enum import Enum

from owrestimator.app.ml import PredictFunction, predict_tas_time_from_wr
from owrestimator.collection.collect import REAL_TIME, Game, GetWorldRecord
from owrestimator.collection.leaderboard_matching import Leaderboard

MAX_ERROR_OF_A_GOOD_ESTIMATE = 0.06
MAX_ERROR_OF_A_FAIR_ESTIMATE = 0.1


class Reliability(Enum):
    GOOD = "good"
    FAIR = "fair"
    LOW = "low"
    UNKNOWN = "unknown"


@dataclass(frozen=True)
class TASPrediction:
    predicted_time: str
    fastest_time: str
    slowest_time: str
    WR_link: str
    WR_time: str
    reliability: Reliability
    typical_error: float
    nb_of_runs: int


def predict_tas_time(
    game: Game,
    leaderboard: Leaderboard,
    get_world_record: GetWorldRecord,
    predict_tas_time_from_wr: PredictFunction = predict_tas_time_from_wr,
) -> TASPrediction | None:
    world_record = get_world_record(
        game.id, leaderboard.category_id, leaderboard.variables, game.timing
    )
    if world_record is None:
        return None

    best_time = predict_tas_time_from_wr(world_record)
    return TASPrediction(
        predicted_time=format_time(best_time.time),
        fastest_time=format_time(best_time.fastest),
        slowest_time=format_time(best_time.slowest),
        WR_link=world_record.weblink,
        WR_time=format_time(world_record.time),
        reliability=rate_reliability(best_time.typical_error, game.timing),
        typical_error=best_time.typical_error,
        nb_of_runs=world_record.nb_of_runs,
    )


def rate_reliability(typical_error: float, timing: str) -> Reliability:
    if timing != REAL_TIME:
        return Reliability.UNKNOWN  # The model only learned from real times.
    if typical_error <= MAX_ERROR_OF_A_GOOD_ESTIMATE:
        return Reliability.GOOD
    if typical_error <= MAX_ERROR_OF_A_FAIR_ESTIMATE:
        return Reliability.FAIR
    return Reliability.LOW


def format_time(seconds: float) -> str:
    """Write a time as speedrunners do: `1:37.303`, `1:00:05.000`."""
    milliseconds = round(seconds * 1000)
    minutes, milliseconds = divmod(milliseconds, 60_000)
    hours, minutes = divmod(minutes, 60)
    rest = f"{milliseconds / 1000:.3f}"
    if hours:
        return f"{hours}:{minutes:02}:{rest:0>6}"
    return f"{minutes}:{rest:0>6}" if minutes else rest
