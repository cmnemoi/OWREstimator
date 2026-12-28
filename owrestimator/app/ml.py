from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

import pandas as pd
from joblib import load

from owrestimator.collection.collect import WorldRecord
from owrestimator.training.dataset import runner_up_gap
from owrestimator.training.retrain import INTERVAL_FILE, MODEL_FILE

MODELS = Path("models")


@dataclass(frozen=True)
class BestTime:
    time: float
    fastest: float
    slowest: float


PredictFunction = Callable[[WorldRecord], BestTime]


def predict_tas_time_from_wr(world_record: WorldRecord) -> BestTime:
    leaderboard = pd.DataFrame(
        {
            "wr_time": [world_record.time],
            "nb_of_runs": [world_record.nb_of_runs],
            "runner_up_gap": [runner_up_gap(world_record.run_times)],
        }
    )
    interval = load(MODELS / INTERVAL_FILE).predict(leaderboard)
    fastest, slowest = interval.loc[0, ["fastest", "slowest"]].astype(float)
    time = float(load(MODELS / MODEL_FILE).predict(leaderboard)[0])
    return BestTime(min(max(time, fastest), slowest), fastest, slowest)
