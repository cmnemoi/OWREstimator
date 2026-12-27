import datetime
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

    predicted_time = predict_tas_time_from_wr(game, world_record)
    return TASPrediction(
        predicted_time=str(datetime.timedelta(seconds=predicted_time)),
        WR_link=world_record.weblink,
        WR_time=str(datetime.timedelta(seconds=world_record.time)),
    )
