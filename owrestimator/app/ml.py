from collections.abc import Callable
from pathlib import Path

import pandas as pd
from joblib import load

from owrestimator.collection.collect import WorldRecord
from owrestimator.training.dataset import runner_up_gap
from owrestimator.training.retrain import MODEL_FILE

MODELS = Path("models")

PredictFunction = Callable[[WorldRecord], float]


def predict_tas_time_from_wr(world_record: WorldRecord) -> float:
    leaderboard = pd.DataFrame(
        {
            "wr_time": [world_record.time],
            "nb_of_runs": [world_record.nb_of_runs],
            "runner_up_gap": [runner_up_gap(world_record.run_times)],
        }
    )
    return float(load(MODELS / MODEL_FILE).predict(leaderboard)[0])
