import datetime
from pathlib import Path
from typing import Callable

import pandas as pd
from joblib import load

from owrestimator.collection.collect import Game, WorldRecord

PredictFunction = Callable[[Game, WorldRecord], float]


def predict_tas_time_from_wr(game: Game, world_record: WorldRecord) -> float:
    model = load(Path("bin/time_prediction.joblib"))
    leaderboard = pd.DataFrame(
        {
            "time": [world_record.time],
            "age": [datetime.date.today().year - game.released_year],
            "nb_of_runs": [world_record.nb_of_runs],
        }
    )
    return model.predict(leaderboard)[0]
