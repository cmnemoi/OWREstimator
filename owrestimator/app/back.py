from dataclasses import dataclass
from typing import Optional

from owrestimator.app.ml import PredictFunction, predict_tas_time_from_wr
from owrestimator.collection.collect import Game, GetWorldRecord
from owrestimator.collection.leaderboard_matching import Leaderboard


@dataclass(frozen=True)
class TASPrediction:
    predicted_time: str
    WR_link: str
    WR_time: str


def predict_tas_time(
    game: Game,
    leaderboard: Leaderboard,
    get_world_record: GetWorldRecord,
    predict_tas_time_from_wr: PredictFunction = predict_tas_time_from_wr,
) -> Optional[TASPrediction]:
    world_record = get_world_record(
        game.id, leaderboard.category_id, leaderboard.variables
    )
    if world_record is None:
        return None

    predicted_time = predict_tas_time_from_wr(world_record)
    return TASPrediction(
        predicted_time=format_time(predicted_time),
        WR_link=world_record.weblink,
        WR_time=format_time(world_record.time),
    )


def format_time(seconds: float) -> str:
    """Write a time as speedrunners do: `1:37.303`, `1:00:05.000`."""
    milliseconds = round(seconds * 1000)
    minutes, milliseconds = divmod(milliseconds, 60_000)
    hours, minutes = divmod(minutes, 60)
    rest = f"{milliseconds / 1000:.3f}"
    if hours:
        return f"{hours}:{minutes:02}:{rest:0>6}"
    return f"{minutes}:{rest:0>6}" if minutes else rest
